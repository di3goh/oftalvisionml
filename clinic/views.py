import csv
import io
import hmac
import json
import os
import re
from datetime import date, timedelta
import requests
from django.contrib import messages
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Count, Q, OuterRef, Subquery
from django.db.models import Sum
from django.db import IntegrityError, transaction, connection as db_connection
from django.http import FileResponse, HttpResponse, HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.cache import never_cache
from .forms import (AppointmentForm, ClinicalEntryForm, MedicalHistoryForm, PatientForm, PrintJobForm,
                    RevenueEntryForm, TechnicalPasswordForm, TechnicalResolutionForm,
                    TechnicalUnlockForm, UploadForm)
from .clinical_text import render_clinical_markdown
from .importers import MODEL_REQUIRED, parse_model_row, parse_row, read_rows
from .ml import appointment_prediction, features, model_info, predict, train
from .models import (ActivityLog, Appointment, ClinicalDocument, ClinicalEntry, MedicalHistory, Patient, PrintJob, RevenueEntry,
                     BookingConversation, InboundWhatsAppMessage, TechnicalAccessCredential,
                     WhatsAppEventLog)
from .audit import log_activity
from .clinical_documents import attach_pdf
from .clinical_forms import ClinicalDocumentForm, ClinicalImageForm, AnnotationForm, medication_formset
from .clinical_workflow import save_entry, diagnosis_text, medication_rows, document_url, document_initial, patient_snapshot
from .models import ClinicalImage, ImageAnnotation, Diagnosis, Medication, ClinicalService, DIAGNOSIS_CATEGORIES
from .booking_bot import bot_hours, process_message
from .whatsapp import WhatsAppConfigurationError, connection, connect, configure_webhook, send_text, webhook_status
from .technical_access import (LOCK_SECONDS, MAX_FAILURES, SESSION_FAILURES_KEY, SESSION_LOCKED_UNTIL_KEY,
                               clear_technical_access, is_technical_access_unlocked,
                               technical_access_required, unlock_technical_access)
from .whatsapp_diagnostics import extract_text_content, record_whatsapp_event


MAX_WHATSAPP_WEBHOOK_BYTES = 256 * 1024
PHONE_JID_PATTERN = re.compile(r"[1-9]\d{7,14}@s\.whatsapp\.net")
LID_JID_PATTERN = re.compile(r"[1-9]\d{5,20}@lid")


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
                            .filter(starts_at__date=selected_day).order_by("starts_at"))
    scheduled = Appointment.objects.filter(status=Appointment.SCHEDULED)
    month_results = Appointment.objects.filter(starts_at__year=today.year, starts_at__month=today.month,
                                               status__in=[Appointment.ATTENDED, Appointment.MISSED])
    completed = month_results.count()
    week_end = week_start + timedelta(days=6)
    grouped_week = {
        (row["starts_at__date"], row["status"]): row["total"]
        for row in (Appointment.objects.filter(starts_at__date__range=(week_start, week_end))
                    .values("starts_at__date", "status").annotate(total=Count("id")))
    }
    chart_days = []
    chart_max = 1
    for day in week_days:
        counts = {
            "scheduled": grouped_week.get((day["date"], Appointment.SCHEDULED), 0),
            "attended": grouped_week.get((day["date"], Appointment.ATTENDED), 0),
            "missed": grouped_week.get((day["date"], Appointment.MISSED), 0),
        }
        chart_max = max(chart_max, *counts.values())
        chart_days.append({"date": day["date"], **counts})
    for day in chart_days:
        day["scheduled_height"] = round(day["scheduled"] / chart_max * 100)
        day["attended_height"] = round(day["attended"] / chart_max * 100)
        day["missed_height"] = round(day["missed"] / chart_max * 100)
    week_attended = sum(grouped_week.get((day["date"], Appointment.ATTENDED), 0) for day in week_days)
    week_cancelled = sum(grouped_week.get((day["date"], Appointment.CANCELLED), 0) for day in week_days)
    week_missed = sum(grouped_week.get((day["date"], Appointment.MISSED), 0) for day in week_days)
    week_finished = week_attended + week_missed
    context = {
        "today": today, "selected_day": selected_day, "week_days": week_days,
        "previous_week": selected_day - timedelta(days=7), "next_week": selected_day + timedelta(days=7),
        "day_appointments": appointments_for_day[:10], "day_count": appointments_for_day.count(),
        "now": timezone.now(),
        "today_count": Appointment.objects.filter(starts_at__date=today).exclude(status=Appointment.CANCELLED).count(),
        "upcoming_count": scheduled.filter(starts_at__gte=timezone.now(), starts_at__lt=timezone.now() + timedelta(days=7)).count(),
        "patient_count": Patient.objects.count(),
        "missed_rate": round(month_results.filter(status=Appointment.MISSED).count() / completed * 100) if completed else 0,
        "missed_count": month_results.filter(status=Appointment.MISSED).count(),
        "chart_days": chart_days,
        "week_attended": week_attended,
        "week_cancelled": week_cancelled,
        "week_missed_rate": round(week_missed / week_finished * 100, 1) if week_finished else 0,
    }
    if request.user.has_perm("clinic.access_technical_dashboard"):
        context["technical_open_events"] = (WhatsAppEventLog.objects
                                              .exclude(level__in=[WhatsAppEventLog.SUCCESS, WhatsAppEventLog.INFO])
                                              .filter(resolved_at__isnull=True).count())
    return render(request, "clinic/dashboard.html", context)

@login_required
def patients(request):
    query = request.GET.get("q", "").strip()[:100]
    records = Patient.objects.all()
    if query:
        records = search_by_words(records, query, "full_name", "phone", "dni")
    page = Paginator(records.order_by("full_name", "pk"), 100).get_page(request.GET.get("page"))
    return render(request, "clinic/patients.html", {"patients": page, "page_obj": page, "page_numbers": page.paginator.get_elided_page_range(page.number), "query": query})


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry"), raise_exception=True)
@never_cache
def clinical_histories(request):
    query = request.GET.get("q", "").strip()[:100]
    imported_date = (Appointment.objects.filter(patient_id=OuterRef('pk'), imported_prior_appointments__isnull=False)
                     .order_by('starts_at', 'pk').values('starts_at')[:1])
    records = Patient.objects.annotate(imported_appointment_date=Subquery(imported_date))
    if query:
        records = search_by_words(records, query, "full_name", "phone", "dni")
    return render(request, "clinic/clinical_histories.html", {"patients": records[:100], "query": query})

@login_required
@require_http_methods(["GET", "POST"])
def patient_new(request):
    form = PatientForm(request.POST or None)
    if request.method == "POST":
        with transaction.atomic():
            _lock_patient_dni(request.POST.get("dni", ""))
            if form.is_valid():
                patient = form.save()
                log_activity(request.user, "created", patient, "Paciente registrado.")
                messages.success(request, "Paciente guardado.")
                if request.POST.get("next_action") == "appointment":
                    return redirect(f"{reverse('appointment_new')}?patient={patient.pk}")
                return redirect("patients")
    return render(request, "clinic/form.html", {"form": form, "title": "Nuevo paciente", "back_url": "patients", "submit_label": "Guardar paciente"})

@login_required
@require_http_methods(["GET", "POST"])
def patient_edit(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    form = PatientForm(request.POST or None, instance=patient)
    if request.method == "POST":
        with transaction.atomic():
            _lock_patient_dni(request.POST.get("dni", ""))
            if form.is_valid():
                patient = form.save()
                log_activity(request.user, "updated", patient, "Datos administrativos del paciente actualizados.")
                messages.success(request, "Paciente actualizado.")
                return redirect("patients")
    return render(request, "clinic/form.html", {"form": form, "title": "Editar paciente", "back_url": "patients", "submit_label": "Guardar cambios", "patient": patient})


def _lock_patient_dni(dni):
    if db_connection.vendor == "postgresql" and re.fullmatch(r"[0-9]{8}", dni.strip()):
        with db_connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s, %s)", [7021, int(dni)])


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry"), raise_exception=True)
@never_cache
def patient_history(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    history = MedicalHistory.objects.filter(patient=patient).first()
    entries = ClinicalEntry.objects.filter(patient=patient).select_related("appointment", "created_by").prefetch_related("diagnoses", "medications", "images", "documents")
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
        log_activity(request.user, "updated", history, "Antecedentes clínicos actualizados.")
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
    source_entry = None
    source_id = request.GET.get("source", "")
    if source_id.isdecimal():
        source_entry = get_object_or_404(ClinicalEntry, pk=source_id, patient=patient)
    initial = {"occurred_at": timezone.localtime(timezone.now()).replace(second=0, microsecond=0),
               "professional_name": "Dr. Anibal Olivera"}
    if request.method == "GET":
        if request.GET.get("kind") == ClinicalEntry.ADDENDUM:
            initial["kind"] = ClinicalEntry.ADDENDUM
        appointment_id = request.GET.get("appointment", "")
        if appointment_id.isdecimal():
            appointment = (Appointment.objects.filter(patient=patient, pk=appointment_id, starts_at__lte=timezone.now())
                           .exclude(status__in=[Appointment.CANCELLED, Appointment.MISSED]).first())
            if appointment:
                initial.update({"appointment": appointment, "occurred_at": appointment.starts_at})
    if source_entry:
        initial.update({field: getattr(source_entry, field) for field in (
            "reason", "illness_duration", "symptoms", "observations", "biomicroscopy", "tonometry_right",
            "tonometry_left", "ophthalmic_observations", "assessment", "plan", "appointment", "occurred_at")})
        initial["kind"] = ClinicalEntry.ADDENDUM
        initial["diagnoses"] = list(source_entry.diagnoses.exclude(catalog_id=None).values_list("catalog_id", flat=True))
    if not source_entry and request.GET.get("mode") == "control":
        initial["visit_mode"] = "control"
    if source_entry:
        initial["visit_mode"] = "full"
    form = ClinicalEntryForm(request.POST or None, patient=patient, initial=initial)
    if source_entry:
        form.fields["kind"].disabled = True
    medications = medication_formset(request.POST if request.method == "POST" else None,
                                    initial=medication_rows(source_entry) if source_entry else None)
    valid_form = form.is_valid() if request.method == "POST" else False
    valid_medications = medications.is_valid() if request.method == "POST" else False
    if valid_form and valid_medications:
        entry = save_entry(form, medications, request.user)
        log_activity(request.user, "created", entry, "Atención añadida a una historia clínica.")
        messages.success(request, "Atención añadida a la historia clínica.")
        if request.POST.get("next_action") == "documents" and request.user.has_perm("clinic.generate_clinicaldocument"):
            return redirect("clinical_entry_documents", pk=entry.pk)
        if request.POST.get("next_action") == "images":
            return redirect("clinical_entry_images", pk=entry.pk)
        return redirect("patient_history", pk=pk)
    return render(request, "clinic/medical_form.html", {
        "patient": patient, "form": form, "title": "Registrar aclaración" if source_entry or initial.get("kind") == ClinicalEntry.ADDENDUM else "Registrar atención", "submit_label": "Guardar atención",
        "source_entry": source_entry,
        "previous_diagnosis_entry": patient.clinical_entries.filter(diagnoses__isnull=False).distinct().prefetch_related("diagnoses").first() if form.is_control else None,
        "clinical_entry_form": True,
        "medications": medications,
        "previous_entry": patient.clinical_entries.filter(kind=ClinicalEntry.VISIT).prefetch_related("diagnoses", "medications").first(),
        "history": MedicalHistory.objects.filter(patient=patient).first(),
        "diagnosis_categories": DIAGNOSIS_CATEGORIES,
        "diagnosis_catalog": list(Diagnosis.objects.values("id", "code", "name", "category")),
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
    day = None
    try:
        day = date.fromisoformat(request.GET.get("day", ""))
    except ValueError:
        pass
    date_from_raw = request.GET.get("date_from", "").strip()
    date_to_raw = request.GET.get("date_to", "").strip()
    date_from = date_to = None
    date_error = ""
    try:
        date_from = date.fromisoformat(date_from_raw) if date_from_raw else None
        date_to = date.fromisoformat(date_to_raw) if date_to_raw else None
        if date_from and date_to and date_from > date_to:
            date_error = "La fecha inicial no puede ser posterior a la fecha final."
    except ValueError:
        date_error = "Ingresa fechas válidas para el rango."
    period = request.GET.get("period", "")
    if period not in {"upcoming", "month"}:
        period = ""
    if date_from_raw or date_to_raw:
        day = None
    if day or date_from_raw or date_to_raw:
        period = ""  # Las fechas explícitas prevalecen sobre el periodo.
    records = Appointment.objects.select_related("patient").all()
    if query:
        records = search_by_words(records, query, "patient__full_name", "patient__phone", "patient__dni")
    if status in dict(Appointment.STATUS_CHOICES):
        records = records.filter(status=status)
    if period == "upcoming":
        now = timezone.now()
        records = records.filter(starts_at__gte=now, starts_at__lt=now + timedelta(days=7))
    elif period == "month":
        today = timezone.localdate()
        records = records.filter(starts_at__year=today.year, starts_at__month=today.month)
    if day:
        records = records.filter(starts_at__date=day)
    if date_error:
        records = records.none()
    else:
        if date_from:
            records = records.filter(starts_at__date__gte=date_from)
        if date_to:
            records = records.filter(starts_at__date__lte=date_to)
    ordering = "starts_at" if day or period == "upcoming" else "-starts_at"
    page = Paginator(records.order_by(ordering, "pk"), 100).get_page(request.GET.get("page"))
    return render(request, "clinic/appointments.html", {"appointments": page, "page_obj": page, "page_numbers": page.paginator.get_elided_page_range(page.number),
                  "query": query, "status": status, "statuses": Appointment.STATUS_CHOICES,
                  "day": day, "date_from": date_from_raw or (day.isoformat() if day else ""), "date_to": date_to_raw or (day.isoformat() if day else ""), "date_error": date_error, "period": period, "today": timezone.localdate(), "result_count": records.count(), "now": timezone.now()})

@transaction.atomic
def save_appointment(form, user):
    appointment = form.save(commit=False)
    is_new = not appointment.pk
    if is_new:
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
    appointment.risk_level = result["level"] if result else ""
    appointment.risk_source = result["source"] if result else ""
    appointment.save(update_fields=["risk_probability", "risk_level", "risk_source"])
    log_activity(user, "created" if is_new else "updated", appointment,
                 "Cita registrada." if is_new else "Cita actualizada.")
    return appointment


def try_save_appointment(form, user):
    return save_appointment(form, user)

@login_required
@require_http_methods(["GET", "POST"])
def appointment_new(request):
    initial = {}
    try:
        selected_day = date.fromisoformat(request.GET.get("day", ""))
        if 2000 <= selected_day.year <= 2100:
            initial["starts_at"] = [selected_day, None]
    except ValueError:
        pass
    patient_id = request.GET.get("patient", "")
    if patient_id.isdecimal():
        patient = Patient.objects.filter(pk=patient_id).first()
        if patient:
            initial["patient"] = patient
    form = AppointmentForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid() and try_save_appointment(form, request.user):
        messages.success(request, "Cita programada.")
        return redirect("appointments")
    return render(request, "clinic/form.html", {"form": form, "title": "Nueva cita", "back_url": "appointments", "submit_label": "Programar cita", "show_today_shortcut": True})

@login_required
@require_http_methods(["GET", "POST"])
def appointment_edit(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    form = AppointmentForm(request.POST or None, instance=appointment)
    if request.method == "POST" and form.is_valid() and try_save_appointment(form, request.user):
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
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry", "clinic.generate_clinicaldocument"), raise_exception=True)
@require_http_methods(["GET", "POST"])
@never_cache
def clinical_documents(request, pk):
    appointment = get_object_or_404(Appointment.objects.select_related("patient"), pk=pk)
    entry = appointment.clinical_entries.filter(kind=ClinicalEntry.VISIT).first()
    return _clinical_documents(request, appointment.patient, appointment, entry)


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry", "clinic.generate_clinicaldocument"), raise_exception=True)
@require_http_methods(["GET", "POST"])
@never_cache
def clinical_entry_documents(request, pk):
    entry = get_object_or_404(ClinicalEntry.objects.select_related("patient", "appointment"), pk=pk)
    return _clinical_documents(request, entry.patient, entry.appointment, entry)


def _clinical_documents(request, patient, appointment, entry):
    document_type = request.GET.get("type", ClinicalDocument.EXAMS)
    if document_type not in dict(ClinicalDocument.TYPE_CHOICES):
        document_type = ClinicalDocument.EXAMS
    draft = None
    draft_id = request.POST.get("draft_id") if request.method == "POST" else request.GET.get("draft")
    if draft_id:
        draft = get_object_or_404(ClinicalDocument, pk=draft_id, patient=patient, status=ClinicalDocument.DRAFT)
        if (request.resolver_match.url_name == "clinical_documents" and not draft.entry_id
                and draft.appointment_id == (appointment.pk if appointment else None)):
            entry = None
        if draft.entry_id != (entry.pk if entry else None) or draft.appointment_id != (appointment.pk if appointment else None):
            return HttpResponseBadRequest("El borrador pertenece a otra atención.")
        document_type = draft.document_type
    if request.method == "POST":
        document_type = draft.document_type if draft else request.POST.get("document_type", document_type)
        if document_type not in dict(ClinicalDocument.TYPE_CHOICES):
            return HttpResponseBadRequest()
        action = request.POST.get("action", "draft")
        if action not in {"draft", "generate", "send"}:
            return HttpResponseBadRequest("Acción de documento no válida.")

    initial = document_initial(entry, appointment, request.user)
    if draft:
        initial.update(draft.payload)
        if document_type == ClinicalDocument.EXAMS:
            selected_names = {item.get("name") for item in draft.payload.get("services", draft.payload.get("selected_services", []))}
            initial["services"] = [str(service.pk) for service in ClinicalService.objects.filter(name__in=selected_names)]
        if document_type == ClinicalDocument.EXAMS:
            selected_names = {item.get("name") for item in draft.payload.get("services", draft.payload.get("selected_services", []))}
            initial["services"] = [str(service.pk) for service in ClinicalService.objects.filter(name__in=selected_names)]
        if document_type == ClinicalDocument.OPTICAL:
            for eye in ("right", "left"):
                if initial.get(f"{eye}_axis"):
                    initial[f"{eye}_axis"] = str(initial[f"{eye}_axis"]).rstrip("°")
    legacy_optical = {}
    if draft and document_type == ClinicalDocument.OPTICAL:
        legacy_optical = draft.payload.get("legacy_optical", {}) or {key: draft.payload[key] for key in ("pupillary_distance", "lens_type", "material", "treatment") if draft.payload.get(key)}
    form = ClinicalDocumentForm(request.POST if request.method == "POST" else None, document_type=document_type, initial=initial)
    source_medications = entry and document_type == ClinicalDocument.MEDICATIONS
    medications = medication_formset(None if source_medications or request.method != "POST" else request.POST,
                                    initial=medication_rows(entry) if source_medications else draft.payload.get("medications", []) if draft else None)
    if source_medications:
        medications.extra = 0
        for item in medications:
            for field in item.fields.values():
                field.disabled = True
        for field in ("diagnosis", "instructions"):
            form.fields[field].disabled = True
            form.initial[field] = diagnosis_text(entry) if field == "diagnosis" else entry.plan
    if request.method == "POST":
        valid = form.is_valid()
        valid_meds = True if source_medications or document_type != ClinicalDocument.MEDICATIONS else medications.is_valid()
        if source_medications and not entry.medications.exists() and not entry.plan:
            form.add_error(None, "Esta atención no tiene tratamiento registrado. Añade una aclaración con las indicaciones correspondientes.")
            valid = False
        if valid and valid_meds:
            payload = form.payload()
            if legacy_optical:
                payload["legacy_optical"] = legacy_optical
            if document_type == ClinicalDocument.MEDICATIONS:
                rows = medication_rows(entry) if source_medications else medications.rows
                if not rows and not (source_medications and entry.plan):
                    form.add_error(None, "Registra al menos un medicamento.")
                else:
                    payload["medications"] = [{**{k: v for k, v in row.items() if k != "DELETE"}, "medication": row["generic_name"]} for row in rows]
            if document_type == ClinicalDocument.EXAMS:
                payload["services"] = payload.get("selected_services", [])
            if not form.errors:
                day = timezone.localtime(entry.occurred_at if entry else appointment.starts_at).date()
                payload["patient_snapshot"] = patient_snapshot(patient, day)
                with transaction.atomic():
                    if draft:
                        document = ClinicalDocument.objects.select_for_update().get(pk=draft.pk)
                        if document.status != ClinicalDocument.DRAFT:
                            return HttpResponseBadRequest("Este documento ya fue generado. Abre su PDF.")
                        document.payload = payload
                        document.issued_on = day
                        document.save()
                    else:
                        document = ClinicalDocument.objects.create(appointment=appointment, entry=entry, patient=patient,
                            issued_on=day, document_type=document_type, payload=payload, created_by=request.user)
                    if action in {"generate", "send"}:
                        attach_pdf(document)
                        document.status = ClinicalDocument.GENERATED
                        document.save(update_fields=["status", "updated_at"])
                    if action == "send":
                        _queue_clinical_document(document, int(form.cleaned_data.get("target_floor") or "2"), request.user)
                log_activity(request.user, "sent_to_print" if action == "send" else "generated" if action == "generate" else "drafted", document, "Documento clínico guardado.")
                messages.success(request, "PDF generado y enviado a la cola de impresiones." if action == "send" else "PDF generado." if action == "generate" else "Borrador guardado. Puedes retomarlo desde los documentos recientes.")
                if action == "send":
                    return redirect(f"{request.path}?type={document_type}")
                return redirect(f"{request.path}?type={document_type}")
    if entry:
        document_filter = Q(entry=entry)
        if appointment:
            document_filter |= Q(appointment=appointment, entry__isnull=True)
        documents = ClinicalDocument.objects.filter(document_filter)
    else:
        documents = ClinicalDocument.objects.filter(appointment=appointment, entry__isnull=True)
    documents = documents.select_related("created_by")[:20]
    return render(request, "clinic/clinical_documents.html", {
        "appointment": appointment, "patient": patient, "entry": entry, "document_type": document_type,
        "form": form, "medications": medications, "source_medications": source_medications, "draft": draft,
        "legacy_optical": legacy_optical,
        "clinical_date": timezone.localtime(entry.occurred_at if entry else appointment.starts_at).date(),
        "document_types": ClinicalDocument.TYPE_CHOICES, "documents": documents,
    })


def _queue_clinical_document(document, floor, user):
    with document.pdf.open("rb") as pdf:
        job = PrintJob(title=document.get_document_type_display(), patient=document.patient, target_floor=floor,
                       note=f"Documento {document.document_number}", created_by=user, original_filename=document.download_filename)
        job.document.save(document.download_filename, ContentFile(pdf.read()), save=False)
        job.save()
    document.status = ClinicalDocument.SENT_TO_PRINT
    document.save(update_fields=["status", "updated_at"])


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry", "clinic.generate_clinicaldocument"), raise_exception=True)
@never_cache
def clinical_document_download(request, pk):
    document = get_object_or_404(ClinicalDocument.objects.select_related("patient"), pk=pk)
    if not document.pdf:
        return HttpResponseBadRequest("Este documento aún no tiene PDF.")
    log_activity(request.user, "downloaded", document, "PDF clínico abierto.")
    response = FileResponse(document.pdf.open("rb"), content_type="application/pdf", as_attachment=True,
                            filename=document.download_filename)
    response["Cache-Control"] = "no-store"
    return response


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry", "clinic.generate_clinicaldocument"), raise_exception=True)
@require_http_methods(["POST"])
def clinical_document_send_to_print(request, pk):
    document = get_object_or_404(ClinicalDocument.objects.select_related("patient"), pk=pk)
    if not document.pdf:
        messages.error(request, "Genera el PDF antes de enviarlo a impresiones.")
        return redirect(document_url(document))
    try:
        floor = int(request.POST.get("target_floor", "2"))
    except ValueError:
        floor = 2
    if floor not in (1, 2, 3):
        floor = 2
    _queue_clinical_document(document, floor, request.user)
    log_activity(request.user, "sent_to_print", document, f"Documento clínico enviado al piso {floor}.")
    messages.success(request, "Documento enviado a la cola de impresiones.")
    return redirect(f"{document_url(document)}?type={document.document_type}")


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry"), raise_exception=True)
@require_http_methods(["GET"])
@never_cache
def clinical_catalog(request):
    query = request.GET.get("q", "").strip()[:100]
    records = Medication.objects.all()
    if query:
        records = search_by_words(records, query, "generic_name", "brand", "composition", "category")
    return JsonResponse({"medications": list(records.values("generic_name", "brand", "composition", "quantity", "presentation", "route", "category")[:100])})


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry"), raise_exception=True)
@never_cache
@require_http_methods(["GET", "POST"])
def clinical_entry_images(request, pk):
    entry = get_object_or_404(ClinicalEntry.objects.select_related("patient"), pk=pk)
    if request.method == "POST" and not request.user.has_perm("clinic.add_clinicalentry"):
        return HttpResponseForbidden()
    form = ClinicalImageForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            ClinicalEntry.objects.select_for_update().get(pk=entry.pk)
            if entry.images.count() >= 50:
                form.add_error(None, "Esta atención ya tiene 50 imágenes. Registra una aclaración para añadir más.")
            else:
                image = form.save(commit=False)
                image.entry = entry
                image.created_by = request.user
                image.save()
                log_activity(request.user, "created", image, "Imagen añadida a una atención.")
                messages.success(request, "Imagen original guardada. Puedes marcar áreas y añadir anotaciones.")
                return redirect("clinical_image_annotate", pk=image.pk)
    return render(request, "clinic/clinical_images.html", {"entry": entry, "patient": entry.patient, "form": form, "images": entry.images.all()})


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry"), raise_exception=True)
@never_cache
@require_http_methods(["GET"])
def clinical_image_original(request, pk):
    image = get_object_or_404(ClinicalImage, pk=pk)
    suffix = image.original.name.rsplit(".", 1)[-1].lower()
    return FileResponse(image.original.open("rb"), content_type="image/png" if suffix == "png" else "image/jpeg")


@login_required
@permission_required(("clinic.view_medicalhistory", "clinic.view_clinicalentry"), raise_exception=True)
@never_cache
@require_http_methods(["GET", "POST"])
def clinical_image_annotate(request, pk):
    image = get_object_or_404(ClinicalImage.objects.select_related("entry__patient"), pk=pk)
    if request.method == "POST" and not request.user.has_perm("clinic.add_clinicalentry"):
        return HttpResponseForbidden()
    latest = image.annotations.first()
    revision = request.GET.get("revision", "")
    shown = get_object_or_404(image.annotations, revision=int(revision)) if revision.isdecimal() else latest
    initial = {"shapes": json.dumps(shown.shapes if shown else []), "note": shown.note if shown else "", "revision": latest.revision if latest else 0}
    form = AnnotationForm(request.POST or None, initial=initial)
    if not request.user.has_perm("clinic.add_clinicalentry"):
        form.fields["note"].disabled = True
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            ClinicalImage.objects.select_for_update().get(pk=image.pk)
            latest = image.annotations.first()
            current = latest.revision if latest else 0
            if form.cleaned_data["revision"] != current:
                form.add_error(None, "Otra persona guardó una versión. Recarga la imagen antes de guardar para conservar ambas anotaciones.")
            else:
                annotation = ImageAnnotation.objects.create(image=image, shapes=form.cleaned_data["shapes"], note=form.cleaned_data["note"],
                    revision=current + 1, created_by=request.user)
                log_activity(request.user, "created", annotation, "Nueva versión de anotaciones de una imagen clínica.")
                messages.success(request, "Anotaciones guardadas. El archivo original y las versiones anteriores se conservan.")
                return redirect("clinical_image_annotate", pk=image.pk)
    shapes = form.cleaned_data.get("shapes", []) if form.is_bound else shown.shapes if shown else []
    return render(request, "clinic/clinical_image_annotate.html", {"image": image, "entry": image.entry, "patient": image.entry.patient,
        "form": form, "shapes": shapes, "versions": image.annotations.select_related("created_by"), "shown": shown})


@login_required
@permission_required("clinic.view_printjob", raise_exception=True)
def print_queue(request):
    floor = request.GET.get("floor", "")
    status = request.GET.get("status", "")
    records = PrintJob.objects.select_related("patient", "created_by", "claimed_by", "printed_by")
    if floor in {"1", "2", "3"}:
        records = records.filter(target_floor=int(floor))
    if status in dict(PrintJob.STATUS_CHOICES):
        records = records.filter(status=status)
    return render(request, "clinic/print_queue.html", {
        "jobs": records[:100], "floor": floor, "status": status,
        "floors": PrintJob.FLOOR_CHOICES, "statuses": PrintJob.STATUS_CHOICES,
    })


@login_required
@permission_required("clinic.add_printjob", raise_exception=True)
@require_http_methods(["GET", "POST"])
def print_job_new(request):
    form = PrintJobForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        job = form.save(commit=False)
        job.created_by = request.user
        job.original_filename = form.cleaned_data["document"].name[:180]
        job.save()
        log_activity(request.user, "created", job, f"Documento enviado a la cola del piso {job.target_floor}.")
        messages.success(request, "Documento añadido a la cola de impresión.")
        return redirect("print_queue")
    return render(request, "clinic/form.html", {
        "form": form, "title": "Enviar documento a impresión", "back_url": "print_queue",
        "submit_label": "Añadir a la cola",
        "form_intro": "Carga un PDF y elige el piso donde debe imprimirse. El archivo solo será accesible para personal autorizado.",
    })


@login_required
@permission_required("clinic.view_printjob", raise_exception=True)
@never_cache
def print_job_download(request, pk):
    job = get_object_or_404(PrintJob, pk=pk)
    log_activity(request.user, "downloaded", job, "Documento de la cola abierto para impresión.")
    response = FileResponse(job.document.open("rb"), content_type="application/pdf",
                            as_attachment=True, filename=job.original_filename or f"documento-{job.pk}.pdf")
    response["Cache-Control"] = "no-store"
    return response


@login_required
@permission_required("clinic.process_printjob", raise_exception=True)
@require_http_methods(["POST"])
def print_job_action(request, pk):
    action = request.POST.get("action", "")
    with transaction.atomic():
        job = get_object_or_404(PrintJob.objects.select_for_update(), pk=pk)
        now = timezone.now()
        if action == "start" and job.status in (PrintJob.PENDING, PrintJob.FAILED):
            job.status, job.claimed_by, job.claimed_at = PrintJob.PRINTING, request.user, now
            summary = f"Impresión tomada en el piso {job.target_floor}."
        elif action == "complete" and job.status == PrintJob.PRINTING:
            job.status, job.printed_by, job.printed_at = PrintJob.PRINTED, request.user, now
            summary = f"Documento marcado como impreso en el piso {job.target_floor}."
        elif action == "fail" and job.status == PrintJob.PRINTING:
            job.status = PrintJob.FAILED
            summary = f"Se registró un error de impresión en el piso {job.target_floor}."
        elif action == "cancel" and job.status in (PrintJob.PENDING, PrintJob.FAILED):
            job.status = PrintJob.CANCELLED
            summary = "Documento retirado de la cola de impresión."
        elif action == "reprint" and job.status == PrintJob.PRINTED:
            job.status, job.claimed_by, job.claimed_at = PrintJob.PENDING, None, None
            job.printed_by, job.printed_at = None, None
            job.reprint_count += 1
            summary = f"Reimpresión solicitada para el piso {job.target_floor}."
        else:
            messages.error(request, "La acción ya no es válida para el estado actual del documento.")
            return redirect("print_queue")
        job.save()
        log_activity(request.user, action, job, summary)
    messages.success(request, summary)
    return redirect("print_queue")


@login_required
@permission_required("clinic.view_revenueentry", raise_exception=True)
def revenue_entries(request):
    month = request.GET.get("month", "")
    number_param = request.GET.get("month_number", "")
    year_param = request.GET.get("year", str(timezone.localdate().year))
    if "month_number" in request.GET:
        month = f"{year_param}-{int(number_param):02d}" if re.fullmatch(r"[0-9]{1,2}", number_param) else ""
    selected_number, selected_year = "", timezone.localdate().year
    records = RevenueEntry.objects.select_related("patient", "created_by")
    if re.fullmatch(r"\d{4}-\d{2}", month):
        year, number = map(int, month.split("-"))
        if 2000 <= year <= 2100 and 1 <= number <= 12:
            records = records.filter(occurred_on__year=year, occurred_on__month=number)
            selected_number, selected_year = str(number), year
    total = records.aggregate(total=Sum("amount"))["total"] or 0
    months = [(str(index), label) for index, label in enumerate(("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"), 1)]
    return render(request, "clinic/revenue_entries.html", {"entries": records[:100], "month": month, "total": total,
        "month_options": months, "selected_number": selected_number, "selected_year": selected_year})


@login_required
@permission_required("clinic.add_revenueentry", raise_exception=True)
@require_http_methods(["GET", "POST"])
def revenue_entry_new(request):
    form = RevenueEntryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        entry = form.save(commit=False)
        entry.created_by = request.user
        entry.save()
        log_activity(request.user, "created", entry, "Ingreso registrado en facturación interna.")
        messages.success(request, "Ingreso registrado.")
        return redirect("revenue_entries")
    return render(request, "clinic/form.html", {
        "form": form, "title": "Registrar ingreso", "back_url": "revenue_entries",
        "submit_label": "Registrar ingreso",
        "form_intro": "Registra el importe, el concepto y el medio de pago. Puedes asociar un paciente si corresponde.",
        "billing_form": True,
    })


@login_required
@permission_required("clinic.view_activitylog", raise_exception=True)
@never_cache
def activity_logs(request):
    action = request.GET.get("action", "").strip()[:40]
    records = ActivityLog.objects.select_related("actor")
    if action:
        records = records.filter(action=action)
    actions = ActivityLog.objects.order_by().values_list("action", flat=True).distinct()
    response = render(request, "clinic/activity_logs.html", {"logs": records[:200], "action": action, "actions": actions})
    response["Cache-Control"] = "no-store"
    return response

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
                rows = read_rows(form.cleaned_data["file"], required=MODEL_REQUIRED)
                for index, row in enumerate(rows, start=2):
                    try:
                        values = parse_model_row(row)
                        prediction = predict(values)
                        results.append({"name": f"Fila {index}", "date": "",
                                        "probability": round(prediction["probability"] * 100), "level": prediction["level"],
                                        "signals": ", ".join(prediction["signals"]), "error": ""})
                    except ValueError as exc:
                        results.append({"name": f"Fila {index}", "error": str(exc)})
                request.session["prediction_results"] = results
            except (ValueError, UnicodeError, OSError, KeyError) as exc:
                form.add_error("file", str(exc))
    prediction_filter = request.GET.get("period", "all")
    if prediction_filter not in {"all", "upcoming", "today"}:
        prediction_filter = "all"
    records = Appointment.objects.select_related("patient").filter(
        risk_probability__isnull=False, risk_source__in=["modelo_inasistencia", "retrospectivo"])
    if prediction_filter == "today":
        records = records.filter(starts_at__date=timezone.localdate()).order_by("starts_at", "pk")
    elif prediction_filter == "upcoming":
        records = records.filter(status=Appointment.SCHEDULED, starts_at__gte=timezone.now()).order_by("starts_at", "pk")
    else:
        records = records.order_by("-starts_at", "-pk")
    page = Paginator(records, 20).get_page(request.GET.get("page"))
    return render(request, "clinic/predictions.html", {"form": form, "results": results, "info": info,
        "recent_predictions": page, "page_obj": page,
        "page_numbers": page.paginator.get_elided_page_range(page.number), "prediction_filter": prediction_filter})

@login_required
@require_http_methods(["POST"])
def train_from_history(request):
    messages.error(request, "El modelo principal se carga desde models/modelo_inasistencia.joblib y no se reentrena desde esta pantalla.")
    return redirect("predictions")

@login_required
def predictions_download(request):
    results = request.session.get("prediction_results", [])
    if not results:
        messages.error(request, "Primero procese un archivo.")
        return redirect("predictions")
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["fila", "riesgo_inasistencia_pct", "nivel", "senales", "error"])
    for row in results:
        writer.writerow([row.get("name", ""), row.get("probability", ""), row.get("level", ""),
                         row.get("signals", ""), row.get("error", "")])
    response = HttpResponse("\ufeff" + output.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="predicciones.csv"'
    response["Cache-Control"] = "no-store"
    return response

@login_required
@require_http_methods(["GET", "POST"])
def whatsapp_connection(request):
    qr = ""
    if request.method == "POST" and request.POST.get("action") in {"activate_bot", "deactivate_bot"}:
        return HttpResponseForbidden("El asistente conversacional está desactivado.")
    try:
        state = connection()
        if request.method == "POST" and state != "open":
            qr = connect()
            state = connection()
            if not qr and state != "open":
                messages.warning(request, "Aún no hay un QR disponible. Actualiza la página y vuelve a intentarlo.")
    except (requests.RequestException, WhatsAppConfigurationError, ValueError):
        state = "unavailable"
        messages.error(request, "No se pudo contactar Evolution API. Revisa que el servicio esté activo.")
    response = render(request, "clinic/whatsapp.html", {"state": state, "qr": qr})
    response["Cache-Control"] = "no-store"
    return response


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def technical_access(request):
    if not request.user.has_perm("clinic.access_technical_dashboard"):
        return HttpResponseForbidden()
    credential = TechnicalAccessCredential.current()
    if not credential:
        if request.user.is_superuser:
            return redirect("technical_password")
        return HttpResponseForbidden("El acceso técnico todavía no está configurado.")
    if is_technical_access_unlocked(request.session, credential):
        return redirect("technical_dashboard")

    now_timestamp = int(timezone.now().timestamp())
    locked_until = int(request.session.get(SESSION_LOCKED_UNTIL_KEY, 0))
    is_locked = locked_until > now_timestamp
    form = TechnicalUnlockForm(request.POST or None)
    if request.method == "POST" and not is_locked and form.is_valid():
        if credential.check_password(form.cleaned_data["password"]):
            unlock_technical_access(request.session, credential)
            next_url = request.POST.get("next", "")
            if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                next_url = reverse("technical_dashboard")
            return redirect(next_url)
        failures = int(request.session.get(SESSION_FAILURES_KEY, 0)) + 1
        request.session[SESSION_FAILURES_KEY] = failures
        if failures >= MAX_FAILURES:
            request.session[SESSION_LOCKED_UNTIL_KEY] = now_timestamp + LOCK_SECONDS
            is_locked = True
        form.add_error(None, "Contraseña técnica incorrecta.")
    if request.method == "POST" and is_locked:
        form.add_error(None, "Demasiados intentos. Espera cinco minutos antes de volver a intentar.")
    response = render(request, "clinic/technical_access.html", {
        "form": form,
        "is_locked": is_locked,
        "next": request.GET.get("next", "")[:300],
    })
    response["Cache-Control"] = "no-store"
    return response


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def technical_password(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden()
    form = TechnicalPasswordForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        credential = TechnicalAccessCredential.current() or TechnicalAccessCredential()
        credential.set_password(form.cleaned_data["password"])
        credential.updated_by = request.user
        credential.save()
        clear_technical_access(request.session)
        messages.success(request, "Contraseña técnica guardada. Las sesiones técnicas anteriores quedaron cerradas.")
        return redirect("technical_access")
    response = render(request, "clinic/technical_password.html", {
        "form": form,
        "credential_exists": TechnicalAccessCredential.current() is not None,
    })
    response["Cache-Control"] = "no-store"
    return response


@technical_access_required
@never_cache
def technical_dashboard(request):
    level = request.GET.get("level", "")
    code = request.GET.get("code", "")
    resolution = request.GET.get("resolution", "all")
    events = WhatsAppEventLog.objects.select_related("resolved_by")
    if level in dict(WhatsAppEventLog.LEVEL_CHOICES):
        events = events.filter(level=level)
    else:
        level = ""
    if code in dict(WhatsAppEventLog.CODE_CHOICES):
        events = events.filter(code=code)
    else:
        code = ""
    if resolution == "open":
        events = events.filter(resolved_at__isnull=True)
    elif resolution == "resolved":
        events = events.filter(resolved_at__isnull=False)
    else:
        resolution = "all"

    since = timezone.now() - timedelta(hours=24)
    recent = WhatsAppEventLog.objects.filter(created_at__gte=since)
    try:
        phone_state = connection()
        bot_active = webhook_status() if phone_state != "missing" else False
    except (requests.RequestException, WhatsAppConfigurationError, ValueError):
        phone_state = "unavailable"
        bot_active = False

    response = render(request, "clinic/technical_dashboard.html", {
        "events": events[:200],
        "level": level,
        "code": code,
        "resolution": resolution,
        "levels": WhatsAppEventLog.LEVEL_CHOICES,
        "codes": WhatsAppEventLog.CODE_CHOICES,
        "accepted_24h": recent.filter(code=WhatsAppEventLog.REPLY_ACCEPTED).count(),
        "warnings_24h": recent.filter(level=WhatsAppEventLog.WARNING).count(),
        "errors_24h": recent.filter(level=WhatsAppEventLog.ERROR).count(),
        "open_events": WhatsAppEventLog.objects.exclude(level__in=[WhatsAppEventLog.SUCCESS, WhatsAppEventLog.INFO]).filter(resolved_at__isnull=True).count(),
        "phone_state": phone_state,
        "bot_active": bot_active,
        "credential": TechnicalAccessCredential.current(),
        "resolution_form": TechnicalResolutionForm(),
    })
    response["Cache-Control"] = "no-store"
    return response


@technical_access_required
@require_http_methods(["POST"])
def technical_event_resolve(request, pk):
    event = get_object_or_404(WhatsAppEventLog, pk=pk)
    form = TechnicalResolutionForm(request.POST)
    if form.is_valid():
        event.resolved_at = timezone.now()
        event.resolved_by = request.user
        event.resolution_note = form.cleaned_data["note"]
        event.save(update_fields=["resolved_at", "resolved_by", "resolution_note"])
        messages.success(request, "Incidencia marcada como revisada.")
    else:
        messages.error(request, "La nota de resolución no es válida.")
    return redirect("technical_dashboard")


@technical_access_required
@require_http_methods(["POST"])
def technical_lock(request):
    clear_technical_access(request.session)
    messages.success(request, "Panel técnico bloqueado.")
    return redirect("technical_access")


@csrf_exempt
@require_http_methods(["POST"])
def whatsapp_reminders_only(request):
    return HttpResponse(status=204)


@csrf_exempt
@require_http_methods(["POST"])
def whatsapp_webhook(request):
    token = os.environ.get("WHATSAPP_WEBHOOK_TOKEN", "")
    received = request.headers.get("X-Oftalvista-Webhook-Token", "")
    if len(token) < 32 or not hmac.compare_digest(token, received):
        return HttpResponseForbidden()
    if len(request.body) > MAX_WHATSAPP_WEBHOOK_BYTES:
        record_whatsapp_event(
            level=WhatsAppEventLog.WARNING, code=WhatsAppEventLog.MALFORMED_PAYLOAD,
            summary="Evolution envió un evento que supera el límite de tamaño.",
        )
        return HttpResponseBadRequest()
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        record_whatsapp_event(
            level=WhatsAppEventLog.WARNING, code=WhatsAppEventLog.MALFORMED_PAYLOAD,
            summary="Evolution envió un cuerpo que no es JSON válido.",
        )
        return HttpResponseBadRequest()
    if not isinstance(payload, dict):
        record_whatsapp_event(
            level=WhatsAppEventLog.WARNING, code=WhatsAppEventLog.MALFORMED_PAYLOAD,
            summary="El evento autenticado no contiene un objeto JSON.",
        )
        return HttpResponseBadRequest()
    if payload.get("event") != "messages.upsert":
        record_whatsapp_event(
            level=WhatsAppEventLog.INFO, code=WhatsAppEventLog.IGNORED_EVENT,
            summary="Se ignoró un evento que no corresponde a un mensaje entrante.",
        )
        return JsonResponse({"ok": True})
    if payload.get("instance") != os.environ.get("EVOLUTION_INSTANCE", "oftalvista"):
        record_whatsapp_event(
            level=WhatsAppEventLog.WARNING, code=WhatsAppEventLog.WRONG_INSTANCE,
            summary="Se ignoró un mensaje dirigido a otra instancia de Evolution.",
        )
        return JsonResponse({"ok": True})
    data = payload.get("data")
    if not isinstance(data, dict):
        record_whatsapp_event(
            level=WhatsAppEventLog.WARNING, code=WhatsAppEventLog.MALFORMED_PAYLOAD,
            summary="El mensaje no contiene la sección de datos esperada.",
        )
        return HttpResponseBadRequest()
    key = data.get("key")
    if not isinstance(key, dict):
        record_whatsapp_event(
            level=WhatsAppEventLog.WARNING, code=WhatsAppEventLog.MALFORMED_PAYLOAD,
            summary="El mensaje no incluye una clave válida de WhatsApp.",
        )
        return HttpResponseBadRequest()
    if key.get("fromMe") is True:
        return JsonResponse({"ok": True})
    if key.get("fromMe") is not False:
        record_whatsapp_event(
            level=WhatsAppEventLog.WARNING, code=WhatsAppEventLog.MALFORMED_PAYLOAD,
            summary="El mensaje no indica si fue enviado por el paciente o por el consultorio.",
            message_id=key.get("id", ""),
        )
        return HttpResponseBadRequest()
    jid = key.get("remoteJid", "")
    message_id = key.get("id", "")
    if not isinstance(jid, str):
        record_whatsapp_event(
            level=WhatsAppEventLog.WARNING, code=WhatsAppEventLog.MALFORMED_PAYLOAD,
            summary="El mensaje no incluye un identificador de chat válido.", message_id=message_id,
        )
        return HttpResponseBadRequest()
    if jid.endswith("@g.us"):
        record_whatsapp_event(
            level=WhatsAppEventLog.INFO, code=WhatsAppEventLog.IGNORED_GROUP,
            summary="Se ignoró un mensaje de grupo; el bot atiende solo chats individuales.",
            message_id=message_id,
        )
        return JsonResponse({"ok": True})
    if jid.endswith(("@broadcast", "@newsletter")):
        record_whatsapp_event(
            level=WhatsAppEventLog.INFO, code=WhatsAppEventLog.IGNORED_BROADCAST,
            summary="Se ignoró un estado, difusión o canal de WhatsApp.", message_id=message_id,
        )
        return JsonResponse({"ok": True})
    phone = None
    reply_target = jid
    diagnostic_jid = ""
    if PHONE_JID_PATTERN.fullmatch(jid):
        phone = "+" + jid.split("@", 1)[0]
        reply_target = phone
        diagnostic_jid = jid
    else:
        if not LID_JID_PATTERN.fullmatch(jid):
            record_whatsapp_event(
                level=WhatsAppEventLog.WARNING, code=WhatsAppEventLog.CONTACT_UNRESOLVED,
                summary="No se pudo asociar el chat con un número telefónico compatible.",
                message_id=message_id,
            )
            return JsonResponse({"ok": True})
        alternative_jid = key.get("remoteJidAlt", "")
        if isinstance(alternative_jid, str) and PHONE_JID_PATTERN.fullmatch(alternative_jid):
            phone = "+" + alternative_jid.split("@", 1)[0]
            diagnostic_jid = alternative_jid
    if not isinstance(message_id, str) or not 1 <= len(message_id) <= 150:
        record_whatsapp_event(
            level=WhatsAppEventLog.WARNING, code=WhatsAppEventLog.MALFORMED_PAYLOAD,
            summary="El mensaje no incluye un identificador utilizable.", jid=diagnostic_jid,
        )
        return HttpResponseBadRequest()
    body, content_kind = extract_text_content(data.get("message"))
    if not isinstance(body, str) or not body.strip():
        record_whatsapp_event(
            level=WhatsAppEventLog.WARNING, code=WhatsAppEventLog.UNSUPPORTED_CONTENT,
            summary=f"El bot no respondió porque recibió {content_kind}, no un texto compatible.",
            jid=diagnostic_jid, message_id=message_id,
        )
        return JsonResponse({"ok": True})
    try:
        processed = process_message(jid, phone, message_id, body)
    except Exception as exc:
        record_whatsapp_event(
            level=WhatsAppEventLog.ERROR, code=WhatsAppEventLog.PROCESSING_ERROR,
            summary="El bot no pudo procesar el mensaje por un error interno.",
            jid=diagnostic_jid, message_id=message_id, error_type=type(exc).__name__,
        )
        return JsonResponse({"ok": False}, status=500)
    if processed:
        record, reply = processed
        record.reply_attempted_at = timezone.now()
        record.save(update_fields=["reply_attempted_at"])
        try:
            send_text(reply_target, reply)
        except (requests.RequestException, WhatsAppConfigurationError, ValueError) as exc:
            record.reply_error = True
            record.save(update_fields=["reply_error"])
            record_whatsapp_event(
                level=WhatsAppEventLog.ERROR, code=WhatsAppEventLog.REPLY_FAILED,
                summary="La respuesta no fue aceptada de forma verificable por Evolution API.",
                jid=diagnostic_jid, message_id=message_id, error_type=type(exc).__name__, inbound=record,
            )
        else:
            record.reply_accepted_at = timezone.now()
            record.save(update_fields=["reply_accepted_at"])
            record_whatsapp_event(
                level=WhatsAppEventLog.SUCCESS, code=WhatsAppEventLog.REPLY_ACCEPTED,
                summary="Evolution API aceptó la respuesta; esto no confirma entrega al teléfono.",
                jid=diagnostic_jid, message_id=message_id, inbound=record,
            )
    else:
        record_whatsapp_event(
            level=WhatsAppEventLog.INFO, code=WhatsAppEventLog.DUPLICATE,
            summary="Evolution repitió un evento ya procesado; no se respondió dos veces.",
            jid=diagnostic_jid, message_id=message_id,
        )
    response = JsonResponse({"ok": True})
    response["Cache-Control"] = "no-store"
    return response
