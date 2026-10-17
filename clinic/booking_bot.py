"""Conservative, Spanish appointment flow for incoming Evolution messages."""
import os
import re
import unicodedata
from datetime import date, datetime, time, timedelta
from django.db import IntegrityError, transaction
from django.utils import timezone
from .ml import appointment_prediction
from .models import Appointment, BookingConversation, InboundWhatsAppMessage, Patient

INTENT_WORDS = ("cita", "turno", "consulta", "agendar", "reservar", "reservacion", "hora", "atencion")
CANCEL_WORDS = ("cancelar", "salir", "detener")
YES_WORDS = ("si", "s", "confirmar", "confirmo", "acepto")
NO_WORDS = ("no", "n")
DATE_RE = re.compile(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$")
TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
PHONE_RE = re.compile(r"^\+?[1-9]\d{7,14}$")


def normalized(value):
    value = unicodedata.normalize("NFKD", value.casefold())
    return " ".join("".join(c for c in value if not unicodedata.combining(c)).split())


def matching_patients(phone, full_name):
    """Match the person's name on a shared phone without guessing from the number."""
    target = normalized(full_name)
    return [patient for patient in Patient.objects.filter(phone=phone).only("id", "full_name")
            if normalized(patient.full_name) == target]


def bot_hours():
    try:
        opening = int(os.environ.get("WHATSAPP_BOT_OPEN_HOUR", "9"))
        closing = int(os.environ.get("WHATSAPP_BOT_CLOSE_HOUR", "18"))
        if not 0 <= opening < closing <= 24:
            raise ValueError
        return opening, closing
    except ValueError:
        return 9, 18


def allowed_slot(starts):
    opening, closing = bot_hours()
    local = timezone.localtime(starts)
    return (local.weekday() < 6 and (opening <= local.hour < closing or (local.hour == closing and local.minute == 0))
            and local.minute in (0, 30) and local.second == 0)


def available_slots(day):
    opening, closing = bot_hours()
    occupied = set(Appointment.objects.filter(
        starts_at__date=day, status=Appointment.SCHEDULED).values_list("starts_at", flat=True))
    now = timezone.now()
    return [slot for hour in range(opening, closing + 1) for minute in (0, 30)
            if (slot := timezone.make_aware(datetime.combine(day, time(hour, minute)))) > now + timedelta(hours=1)
            and allowed_slot(slot) and slot not in occupied]


def reset(conversation):
    conversation.step = "idle"
    conversation.full_name = ""
    conversation.appointment_reason = ""
    conversation.requested_date = None
    conversation.starts_at = None
    conversation.reminder_consent = None


def flow(conversation, incoming):
    text = normalized(incoming[:500])
    if text in CANCEL_WORDS:
        reset(conversation)
        return "Solicitud detenida. Si deseas una cita, escribe CITA."
    if conversation.step == "idle":
        if any(re.search(rf"\b{word}\b", text) for word in INTENT_WORDS):
            reset(conversation)
            if conversation.phone:
                conversation.step = "name"
                return "Te ayudo a reservar una cita. Escribe tu nombre y apellido completos. Puedes escribir CANCELAR en cualquier momento."
            conversation.step = "phone"
            return ("Te ayudo a reservar una cita. Para identificar tu ficha, escribe tu número de WhatsApp "
                    "con código de país, por ejemplo +51987654321. Puedes escribir CANCELAR en cualquier momento.")
        return "Hola, soy el asistente de Oftalvista. Para reservar una cita escribe CITA. Para otros asuntos, comunícate con recepción."
    if conversation.step == "phone":
        candidate = re.sub(r"[\s()-]", "", incoming.strip())
        if not PHONE_RE.fullmatch(candidate):
            return "Escribe tu número con código de país, por ejemplo +51987654321."
        conversation.phone = "+" + candidate.lstrip("+")
        conversation.step = "name"
        return "Escribe tu nombre y apellido completos, por favor."
    if conversation.step == "name":
        name = " ".join(incoming.strip().split())
        if len(name) < 5 or len(name) > 160 or len(name.split()) < 2 or not any(c.isalpha() for c in name):
            return "Escribe tu nombre y apellido completos, por favor."
        if len(matching_patients(conversation.phone, name)) > 1:
            reset(conversation)
            return "Hay más de una ficha con esos datos. Contacta a recepción para reservar tu cita."
        conversation.full_name = name
        conversation.step = "date"
        return ("Indica el día que deseas en formato DD/MM/AAAA. Atendemos de lunes a sábado. "
                "Si aún no tienes ficha, la crearé al confirmar la cita.")
    if conversation.step == "date":
        match = DATE_RE.fullmatch(text)
        if not match:
            return "Escribe la fecha en formato DD/MM/AAAA, por ejemplo 25/09/2026."
        try:
            requested = date(int(match[3]), int(match[2]), int(match[1]))
        except ValueError:
            return "Esa fecha no existe. Escribe una fecha válida en formato DD/MM/AAAA."
        if not timezone.localdate() <= requested <= timezone.localdate() + timedelta(days=90):
            return "Elige una fecha entre hoy y los próximos 90 días."
        if requested.weekday() == 6:
            return "Los domingos no hay atención. Elige otro día."
        conversation.requested_date = requested
        slots = available_slots(requested)
        if not slots:
            return "Ese día ya no tiene horarios disponibles. Indica otra fecha en formato DD/MM/AAAA."
        conversation.step = "time"
        examples = ", ".join(timezone.localtime(slot).strftime("%H:%M") for slot in slots[:8])
        return f"Para el {requested:%d/%m/%Y} hay horarios disponibles, por ejemplo: {examples}. Indica una hora en formato HH:MM."
    if conversation.step == "time":
        # A new date can be supplied without restarting the conversation.
        if DATE_RE.fullmatch(text):
            conversation.step = "date"
            return flow(conversation, incoming)
        match = TIME_RE.fullmatch(text)
        if not match or int(match[1]) > 23 or int(match[2]) > 59:
            return "Escribe una hora en formato HH:MM, por ejemplo 10:30. También puedes indicar otra fecha."
        starts = timezone.make_aware(datetime.combine(conversation.requested_date, time(int(match[1]), int(match[2]))))
        if not allowed_slot(starts):
            opening, closing = bot_hours()
            return f"Elige una hora en punto o y media, entre {opening:02d}:00 y {closing:02d}:00."
        if starts not in available_slots(conversation.requested_date):
            others = available_slots(conversation.requested_date)
            if not others:
                conversation.step = "date"
                return "Ese día ya está completo. Indica otra fecha en formato DD/MM/AAAA."
            choices = ", ".join(timezone.localtime(slot).strftime("%H:%M") for slot in others[:6])
            return f"Esa hora ya está ocupada. Puedes elegir {choices}, o indicar otra fecha."
        conversation.starts_at = starts
        conversation.step = "reason"
        return "Indica brevemente el motivo de tu cita (por ejemplo, control visual). No envíes diagnósticos ni detalles médicos. Si prefieres no indicarlo, responde OMITIR."
    if conversation.step == "reason":
        reason = " ".join(incoming.strip().split())
        if normalized(reason) == "omitir":
            reason = ""
        elif len(reason) < 3 or len(reason) > 160:
            return "Escribe un motivo breve de 3 a 160 caracteres, o responde OMITIR."
        conversation.appointment_reason = reason
        conversation.step = "consent"
        return "¿Aceptas recibir recordatorios de esta cita por WhatsApp? Responde SÍ o NO. La reserva no depende de tu respuesta."
    if conversation.step == "consent":
        if text not in YES_WORDS + NO_WORDS:
            return "Responde SÍ o NO para los recordatorios."
        conversation.reminder_consent = text in YES_WORDS
        conversation.step = "confirm"
        local = timezone.localtime(conversation.starts_at)
        return (f"Confirma tu reserva: {conversation.full_name}, {local:%d/%m/%Y} a las {local:%H:%M}. "
                "Responde CONFIRMAR para crear la cita o CANCELAR para detenerla.")
    if conversation.step == "confirm":
        if text not in ("confirmar", "confirmo", "si", "s"):
            return "Responde CONFIRMAR para registrar la cita o CANCELAR para detenerla."
        if conversation.starts_at not in available_slots(conversation.requested_date):
            conversation.step = "time" if available_slots(conversation.requested_date) else "date"
            return "Ese horario acaba de ocuparse. Indica otra hora disponible u otra fecha."
        existing = matching_patients(conversation.phone, conversation.full_name)
        if len(existing) > 1:
            reset(conversation)
            return "Hay más de una ficha con esos datos. Contacta a recepción para reservar tu cita."
        # A savepoint keeps the conversation usable if a simultaneous booking wins.
        try:
            with transaction.atomic():
                if existing:
                    patient = existing[0]
                    if patient.whatsapp_opt_in != bool(conversation.reminder_consent):
                        patient.whatsapp_opt_in = bool(conversation.reminder_consent)
                        patient.save(update_fields=["whatsapp_opt_in"])
                else:
                    patient = Patient.objects.create(full_name=conversation.full_name,
                                                     phone=conversation.phone,
                                                     whatsapp_opt_in=bool(conversation.reminder_consent))
                appointment = Appointment.objects.create(patient=patient, starts_at=conversation.starts_at,
                                                         reason=conversation.appointment_reason,
                                                         booking_channel=Appointment.WHATSAPP)
        except IntegrityError:
            conversation.step = "time" if available_slots(conversation.requested_date) else "date"
            return "Ese horario acaba de ocuparse. Indica otra hora u otra fecha."
        try:
            prediction = appointment_prediction(appointment)
            if prediction:
                Appointment.objects.filter(pk=appointment.pk).update(
                    risk_probability=prediction["probability"], risk_level=prediction["level"],
                    risk_source=prediction["source"])
        except (OSError, ValueError, KeyError):
            # Prediction is optional; a booked appointment remains valid.
            pass
        local = timezone.localtime(appointment.starts_at)
        reset(conversation)
        return f"Tu cita quedó registrada para el {local:%d/%m/%Y} a las {local:%H:%M}. Te esperamos en Oftalvista."
    reset(conversation)
    return "Para reservar una cita escribe CITA."


def process_message(remote_jid, phone, message_id, body):
    """Return a new reply record, or None when Evolution redelivers a message."""
    with transaction.atomic():
        conversation, _ = BookingConversation.objects.get_or_create(
            remote_jid=remote_jid, defaults={"phone": phone})
        conversation = BookingConversation.objects.select_for_update().get(pk=conversation.pk)
        if phone and not conversation.phone:
            conversation.phone = phone
        if InboundWhatsAppMessage.objects.filter(message_id=message_id).exists():
            return None
        if conversation.updated_at < timezone.now() - timedelta(minutes=30):
            reset(conversation)
        reply = flow(conversation, body)
        conversation.save()
        return (InboundWhatsAppMessage.objects.create(
            message_id=message_id, conversation=conversation), reply)
