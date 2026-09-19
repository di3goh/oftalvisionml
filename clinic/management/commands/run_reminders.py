import os
import time
from datetime import timedelta
import requests
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from clinic.models import Appointment, BookingConversation, InboundWhatsAppMessage, WhatsAppEventLog
from clinic.reminders import reminder_window_hours
from clinic.whatsapp import WhatsAppConfigurationError, connection, send_reminder

class Command(BaseCommand):
    help = "Send due WhatsApp appointment reminders; --once runs one cycle."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):
        while True:
            self.run_cycle()
            if options["once"]:
                return
            time.sleep(60)

    def run_cycle(self):
        now = timezone.now()
        if getattr(self, "last_bot_cleanup", None) != now.date():
            WhatsAppEventLog.objects.filter(created_at__lt=now - timedelta(days=30)).delete()
            InboundWhatsAppMessage.objects.filter(created_at__lt=now - timedelta(days=30)).delete()
            BookingConversation.objects.filter(updated_at__lt=now - timedelta(days=30)).delete()
            self.last_bot_cleanup = now.date()
        if not os.environ.get("EVOLUTION_API_KEY"):
            return
        try:
            if connection() != "open":
                return
        except (requests.RequestException, WhatsAppConfigurationError, ValueError):
            return
        hours = reminder_window_hours()
        # A single claim is recorded before the API call. An ambiguous API failure
        # is not retried automatically, so patients do not receive duplicates.
        due_ids = Appointment.objects.filter(status=Appointment.SCHEDULED, reminder_attempts=0,
                    patient__whatsapp_opt_in=True, starts_at__gt=now,
                    starts_at__lte=now + timedelta(hours=hours)).exclude(patient__phone="").values_list("pk", flat=True)[:100]
        for pk in due_ids:
            with transaction.atomic():
                appointment = (Appointment.objects.select_for_update().select_related("patient")
                               .filter(pk=pk, status=Appointment.SCHEDULED, reminder_attempts=0).first())
                if not appointment:
                    continue
                appointment.reminder_attempts = 1
                appointment.save(update_fields=["reminder_attempts"])
            try:
                message_id = send_reminder(appointment)
                appointment.reminder_message_id = message_id
                appointment.reminder_sent_at = timezone.now()
                appointment.save(update_fields=["reminder_message_id", "reminder_sent_at"])
                self.stdout.write(f"Reminder submitted for appointment {pk}")
            except (requests.RequestException, WhatsAppConfigurationError, ValueError) as exc:
                appointment.reminder_error = str(exc)[:250]
                appointment.save(update_fields=["reminder_error"])
                self.stderr.write(f"Reminder failed for appointment {pk}: {type(exc).__name__}")
