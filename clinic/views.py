import csv
import io
import hmac
import json
import os
import re
from datetime import date, timedelta
import requests
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.cache import never_cache
from .forms import AppointmentForm, ClinicalEntryForm, MedicalHistoryForm, PatientForm, UploadForm
from .clinical_text import render_clinical_markdown
from .importers import parse_row, read_rows
from .ml import appointment_prediction, features, model_info, predict, train
from .models import Appointment, ClinicalEntry, MedicalHistory, Patient, BookingConversation, InboundWhatsAppMessage
from .booking_bot import bot_hours, process_message
from .whatsapp import WhatsAppConfigurationError, connection, connect, configure_webhook, send_text, webhook_status


def search_by_words(records, query, *fields):
    for word in query.split():
        choices = Q()
        for field in fields:
            choices |= Q(**{f"{field}__icontains": word})
        records = records.filter(choices)
    return records


@login_required
def dashboard(request):
    today = timezone.localdate()
    try:
        selected_day = date.fromisoformat(request.GET.get("day", ""))
        if abs((selected_day - today).days) > 365:
            selected_day = today
    except ValueError:
        selected_day = today
    week_start = selected_day - timedelta(days=selected_day.weekday())
    week_days = [{"date": week_start + timedelta(days=offset),
                  "selected": selected_day == week_start + timedelta(days=offset)} for offset in range(7)]
    appointments_for_day = (Appointment.objects.select_related("patient")
                            .filter(starts_at__date=selected_day).order_by("starts_at")[:10])
    scheduled = Appointment.objects.filter(status=Appointment.SCHEDULED)
    month_results = Appointment.objects.filter(starts_at__year=today.year, starts_at__month=today.month,
                                               status__in=[Appointment.ATTENDED, Appointment.MISSED])
    completed = month_results.count()
    info = model_info()
    context = {
        "today": today, "selected_day": selected_day, "week_days": week_days,
        "previous_week": selected_day - timedelta(days=7), "next_week": selected_day + timedelta(days=7),
        "day_appointments": appointments_for_day,
        "today_count": Appointment.objects.filter(starts_at__date=today).exclude(status=Appointment.CANCELLED).count(),
        "upcoming_count": scheduled.filter(starts_at__gte=timezone.now(), starts_at__lt=timezone.now() + timedelta(days=7)).count(),
        "patient_count": Patient.objects.count(),
        "missed_rate": round(month_results.filter(status=Appointment.MISSED).count() / completed * 100) if completed else 0,
        "missed_count": month_results.filter(status=Appointment.MISSED).count(),
        "reminder_errors": scheduled.filter(reminder_error__gt="").count(),
        "high_risk_count": scheduled.filter(risk_probability__gte=.6, starts_at__gte=timezone.now()).count(),
        "recent_patients": Patient.objects.order_by("-created_at")[:5], "model_info": info,
    }
    return render(request, "clinic/dashboard.html", context)

@login_required
def patients(request):
    query = request.GET.get("q", "").strip()[:100]
    records = Patient.objects.all()
    if query:
        records = search_by_words(records, query, "full_name", "phone")
    return render(request, "clinic/patients.html", {"patients": records[:100], "query": query})

@login_required
@require_http_methods(["GET", "POST"])
def patient_new(request):
    form = PatientForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Paciente guardado.")
        return redirect("patients")
    return render(request, "clinic/form.html", {"form": form, "title": "Nuevo paciente", "back_url": "patients", "submit_label": "Guardar paciente"})

@login_required
@require_http_methods(["GET", "POST"])
def patient_edit(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    form = PatientForm(request.POST or None, instance=patient)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Paciente actualizado.")
        return redirect("patients")
    return render(request, "clinic/form.html", {"form": form, "title": "Editar paciente", "back_url": "patients", "submit_label": "Guardar cambios", "patient": patient})


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry"), raise_exception=True)
@never_cache
def patient_history(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    history = MedicalHistory.objects.filter(patient=patient).first()
    entries = ClinicalEntry.objects.filter(patient=patient).select_related("appointment", "created_by")
    appointments_for_patient = Appointment.objects.filter(patient=patient).order_by("-starts_at")
    return render(request, "clinic/medical_history.html", {
        "patient": patient, "history": history, "entries": entries,
        "appointments_for_patient": appointments_for_patient, "now": timezone.now(),
    })


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry",
                      "clinic.add_medicalhistory", "clinic.change_medicalhistory"), raise_exception=True)
@never_cache
@require_http_methods(["GET", "POST"])
def patient_history_edit(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    history = MedicalHistory.objects.filter(patient=patient).first()
    form = MedicalHistoryForm(request.POST or None, instance=history)
    if request.method == "POST" and form.is_valid():
        history = form.save(commit=False)
        history.patient = patient
        history.updated_by = request.user
        history.save()
        messages.success(request, "Antecedentes clínicos guardados.")
        return redirect("patient_history", pk=pk)
    return render(request, "clinic/medical_form.html", {
        "patient": patient, "form": form, "title": "Antecedentes clínicos", "submit_label": "Guardar antecedentes",
    })


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry", "clinic.add_clinicalentry"), raise_exception=True)
@never_cache
@require_http_methods(["GET", "POST"])
def clinical_entry_new(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    initial = {"occurred_at": timezone.localtime(timezone.now()).replace(second=0, microsecond=0),
               "professional_name": request.user.get_full_name().strip() or request.user.username}
    if request.method == "GET":
        if request.GET.get("kind") == ClinicalEntry.ADDENDUM:
            initial["kind"] = ClinicalEntry.ADDENDUM
        appointment_id = request.GET.get("appointment", "")
        if appointment_id.isdecimal():
            appointment = (Appointment.objects.filter(patient=patient, pk=appointment_id, starts_at__lte=timezone.now())
                           .exclude(status__in=[Appointment.CANCELLED, Appointment.MISSED]).first())
            if appointment:
                initial.update({"appointment": appointment, "occurred_at": appointment.starts_at})
    form = ClinicalEntryForm(request.POST or None, patient=patient, initial=initial)
    if request.method == "POST" and form.is_valid():
        entry = form.save(commit=False)
        entry.note_format = ClinicalEntry.MARKDOWN
        entry.created_by = request.user
        entry.save()
        messages.success(request, "Atención añadida a la historia clínica.")
        return redirect("patient_history", pk=pk)
    return render(request, "clinic/medical_form.html", {
        "patient": patient, "form": form, "title": "Registrar atención", "submit_label": "Guardar atención",
        "clinical_entry_form": True,
    })


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry", "clinic.add_clinicalentry"), raise_exception=True)
@never_cache
@require_http_methods(["POST"])
def clinical_entry_preview(request, pk):
    get_object_or_404(Patient, pk=pk)
    note = request.POST.get("reason", "")
    if len(note) > 12000:
        return HttpResponseBadRequest("La nota supera el límite permitido.")
    return JsonResponse({"html": str(render_clinical_markdown(note))})

@login_required
def appointments(request):
    query = request.GET.get("q", "").strip()[:100]
    status = request.GET.get("status", "")
    records = Appointment.objects.select_related("patient").all()
    if query:
        records = search_by_words(records, query, "patient__full_name", "patient__phone")
    if status in dict(Appointment.STATUS_CHOICES):
        records = records.filter(status=status)
    return render(request, "clinic/appointments.html", {"appointments": records.order_by("-starts_at")[:100],
                  "query": query, "status": status, "statuses": Appointment.STATUS_CHOICES})

def save_appointment(form, user):
    appointment = form.save(commit=False)
    if not appointment.pk:
        appointment.created_by = user
    else:
        previous = Appointment.objects.get(pk=appointment.pk)
        if previous.starts_at != appointment.starts_at or previous.patient_id != appointment.patient_id:
            appointment.reminder_sent_at = None
            appointment.reminder_message_id = ""
            appointment.reminder_attempts = 0
            appointment.reminder_error = ""
    appointment.save()
    result = appointment_prediction(appointment)
    appointment.risk_probability = result["probability"] if result else None
    appointment.risk_source = result["source"] if result else ""
    appointment.save(update_fields=["risk_probability", "risk_source"])
    return appointment

@login_required
@require_http_methods(["GET", "POST"])
def appointment_new(request):
    form = AppointmentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        save_appointment(form, request.user)
        messages.success(request, "Cita programada.")
        return redirect("appointments")
    return render(request, "clinic/form.html", {"form": form, "title": "Nueva cita", "back_url": "appointments", "submit_label": "Programar cita"})

@login_required
@require_http_methods(["GET", "POST"])
def appointment_edit(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    form = AppointmentForm(request.POST or None, instance=appointment)
    if request.method == "POST" and form.is_valid():
        save_appointment(form, request.user)
        messages.success(request, "Cita actualizada.")
        return redirect("appointments")
    return render(request, "clinic/form.html", {"form": form, "title": "Editar cita", "back_url": "appointments",
                   "submit_label": "Guardar cambios", "appointment": appointment})

@login_required
@require_http_methods(["POST"])
def reminder_retry(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    if (appointment.status == Appointment.SCHEDULED and appointment.starts_at > timezone.now()
            and appointment.reminder_error and appointment.reminder_attempts > 0):
        appointment.reminder_attempts = 0
        appointment.reminder_error = ""
        appointment.save(update_fields=["reminder_attempts", "reminder_error"])
        messages.success(request, "Recordatorio puesto en cola para un nuevo intento.")
    else:
        messages.error(request, "Esta cita no tiene un recordatorio fallido que se pueda reintentar.")
    return redirect("appointment_edit", pk=pk)

@login_required
@require_http_methods(["GET", "POST"])
def predictions(request):
    info = model_info()
    form = UploadForm(request.POST or None, request.FILES or None)
    results = []
    if request.method == "POST" and form.is_valid():
        if not info:
            form.add_error(None, "Aún no hay un modelo entrenado. Entrene uno con datos históricos.")
        else:
            try:
                rows = read_rows(form.cleaned_data["file"])
                for index, row in enumerate(rows, start=2):
                    try:
                        name, starts, booked, missed, visits = parse_row(row)
                        prediction = predict(starts, booked, missed, visits)
                        results.append({"name": name, "date": timezone.localtime(starts).strftime("%d/%m/%Y %H:%M"),
                                        "probability": round(prediction["probability"] * 100), "level": prediction["level"],
                                        "signals": ", ".join(prediction["signals"]), "error": ""})
                    except ValueError as exc:
                        results.append({"name": f"Fila {index}", "error": str(exc)})
                request.session["prediction_results"] = results
            except (ValueError, UnicodeError, OSError, KeyError) as exc:
                form.add_error("file", str(exc))
    return render(request, "clinic/predictions.html", {"form": form, "results": results, "info": info})

@login_required
@require_http_methods(["POST"])
def train_from_history(request):
    history = (Appointment.objects.select_related("patient")
               .filter(status__in=[Appointment.ATTENDED, Appointment.MISSED])
               .order_by("starts_at"))
    rows = []
    for appointment in history:
        previous = appointment.patient.appointments.filter(starts_at__lt=appointment.booked_at)
        missed = previous.filter(status=Appointment.MISSED).count()
        visits = previous.filter(status__in=[Appointment.ATTENDED, Appointment.MISSED]).count()
        rows.append((features(appointment.starts_at, appointment.booked_at, missed, visits),
                     int(appointment.status == Appointment.MISSED)))
    try:
        metrics = train(rows, source="historico_real", chronological=True)
        messages.success(request, f"Modelo entrenado con {metrics['sample_count']} citas. AUC de prueba: {metrics['roc_auc']:.2f}.")
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect("predictions")

@login_required
def predictions_download(request):
    results = request.session.get("prediction_results", [])
    if not results:
        messages.error(request, "Primero procese un archivo.")
        return redirect("predictions")
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["nombre", "fecha_cita", "riesgo_inasistencia_pct", "nivel", "senales", "error"])
    for row in results:
        writer.writerow([row.get("name", ""), row.get("date", ""), row.get("probability", ""),
                         row.get("level", ""), row.get("signals", ""), row.get("error", "")])
    response = HttpResponse("\ufeff" + output.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="predicciones.csv"'
    response["Cache-Control"] = "no-store"
    return response

@login_required
@require_http_methods(["GET", "POST"])
def whatsapp_connection(request):
    qr = ""
    bot_active = False
    try:
        state = connection()
        if request.method == "POST" and request.POST.get("action") == "activate_bot":
            if not request.user.is_staff:
                return HttpResponseForbidden()
            if state != "open":
                messages.error(request, "Primero conecta WhatsApp antes de activar el asistente.")
            else:
                configure_webhook()
                messages.success(request, "Asistente de citas activado. Los mensajes entrantes se atenderán automáticamente.")
        elif request.method == "POST" and request.POST.get("action") == "deactivate_bot":
            if not request.user.is_staff:
                return HttpResponseForbidden()
            configure_webhook(enabled=False)
            messages.success(request, "Bot apagado. Los recordatorios siguen disponibles.")
        elif request.method == "POST" and state != "open":
            qr = connect()
            state = connection()
            if not qr and state != "open":
                messages.warning(request, "Aún no hay un QR disponible. Actualiza la página y vuelve a intentarlo.")
        if state != "missing":
            bot_active = webhook_status()
    except (requests.RequestException, WhatsAppConfigurationError, ValueError):
        state = "unavailable"
        messages.error(request, "No se pudo contactar Evolution API. Revisa que el servicio esté activo.")
    bot_open, bot_close = bot_hours()
    reply_errors = (InboundWhatsAppMessage.objects.filter(reply_error=True)
                    .select_related("conversation").order_by("-created_at")[:5])
    response = render(request, "clinic/whatsapp.html", {"state": state, "qr": qr,
                                                        "bot_active": bot_active,
                                                        "bot_open": bot_open, "bot_close": bot_close,
                                                        "bot_conversations": BookingConversation.objects.count(),
                                                        "bot_reply_errors": InboundWhatsAppMessage.objects.filter(reply_error=True).count(),
                                                        "recent_reply_errors": reply_errors})
    response["Cache-Control"] = "no-store"
    return response

@csrf_exempt
@require_http_methods(["POST"])
def whatsapp_webhook(request):
    token = os.environ.get("WHATSAPP_WEBHOOK_TOKEN", "")
    received = request.headers.get("X-Oftalvista-Webhook-Token", "")
    if len(token) < 32 or not hmac.compare_digest(token, received):
        return HttpResponseForbidden()
    if len(request.body) > 16384:
        return HttpResponseBadRequest()
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return HttpResponseBadRequest()
    if not isinstance(payload, dict) or payload.get("event") != "messages.upsert" or payload.get("instance") != os.environ.get("EVOLUTION_INSTANCE", "oftalvista"):
        return JsonResponse({"ok": True})
    data = payload.get("data")
    if not isinstance(data, dict):
        return HttpResponseBadRequest()
    key = data.get("key")
    if not isinstance(key, dict) or key.get("fromMe") is not False:
        return JsonResponse({"ok": True})
    jid = key.get("remoteJid", "")
    message_id = key.get("id", "")
    if not isinstance(jid, str) or not re.fullmatch(r"[1-9]\d{7,14}@s\.whatsapp\.net", jid):
        return JsonResponse({"ok": True})
    if not isinstance(message_id, str) or not 1 <= len(message_id) <= 150:
        return HttpResponseBadRequest()
    message = data.get("message") or {}
    if not isinstance(message, dict):
        return JsonResponse({"ok": True})
    extended = message.get("extendedTextMessage")
    body = message.get("conversation") or (extended.get("text") if isinstance(extended, dict) else None)
    if not isinstance(body, str) or not body.strip():
        return JsonResponse({"ok": True})
    phone = "+" + jid.split("@", 1)[0]
    processed = process_message(phone, message_id, body)
    if processed:
        record, reply = processed
        record.reply_attempted_at = timezone.now()
        record.save(update_fields=["reply_attempted_at"])
        try:
            send_text(phone, reply)
        except (requests.RequestException, WhatsAppConfigurationError, ValueError):
            record.reply_error = True
            record.save(update_fields=["reply_error"])
        else:
            record.reply_accepted_at = timezone.now()
            record.save(update_fields=["reply_accepted_at"])
    response = JsonResponse({"ok": True})
    response["Cache-Control"] = "no-store"
    return response
