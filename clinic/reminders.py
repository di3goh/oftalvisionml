"""Shared reminder timing and admin-facing status; no external requests here."""

import os
from datetime import timedelta

from django.utils import timezone


def reminder_window_hours():
    try:
        configured = int(os.environ.get("REMINDER_HOURS_BEFORE", "24"))
    except ValueError:
        configured = 24
    return max(1, min(168, configured))


def reminder_display(appointment, *, now=None):
    now = now or timezone.now()
    if appointment.reminder_sent_at:
        return {
            "label": "Envío aceptado", "tone": "success", "at": appointment.reminder_sent_at,
            "description": "Evolution API aceptó el mensaje; la entrega al teléfono aún no está confirmada.",
        }
    if appointment.reminder_error:
        return {"label": "Error de envío", "tone": "danger", "at": None,
                "description": "Revisa el error antes de decidir si conviene reintentar."}
    if appointment.reminder_attempts:
        return {"label": "Intento registrado", "tone": "warning", "at": None,
                "description": "El envío se intentó, pero no hay confirmación registrada. Verifica antes de reintentar."}
    if appointment.status != "scheduled":
        return {"label": "No aplica", "tone": "neutral", "at": None,
                "description": "Solo se recuerdan citas programadas."}
    if not appointment.patient.whatsapp_opt_in:
        return {"label": "Sin autorización", "tone": "neutral", "at": None,
                "description": "El paciente no autorizó recordatorios por WhatsApp."}
    if not appointment.patient.phone:
        return {"label": "Sin teléfono", "tone": "neutral", "at": None,
                "description": "Registra un número de WhatsApp antes de enviar recordatorios."}
    if appointment.starts_at <= now:
        return {"label": "Cita vencida", "tone": "neutral", "at": None,
                "description": "La cita ya pasó y no se enviará un recordatorio."}

    scheduled_at = appointment.starts_at - timedelta(hours=reminder_window_hours())
    if scheduled_at <= now:
        return {"label": "Pendiente de envío", "tone": "warning", "at": None,
                "description": "La cita ya está en la ventana de envío; saldrá cuando el servicio esté conectado y el worker la procese."}
    return {"label": "Programado", "tone": "scheduled", "at": scheduled_at,
            "description": "El sistema comenzará a intentar el envío desde esta fecha y hora, si WhatsApp está conectado."}
