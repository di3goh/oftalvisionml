from datetime import datetime, timedelta
from datetime import date
from decimal import Decimal
from io import BytesIO
import tempfile
from pathlib import Path
from unittest.mock import patch
from unittest import skip
import requests
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from openpyxl import Workbook
from .importers import parse_row, read_rows
from .models import (ActivityLog, Appointment, ClinicalDocument, ClinicalEntry, Patient, PrintJob,
                     RevenueEntry, TechnicalAccessCredential, WhatsAppEventLog)
from .clinical_documents import attach_pdf, build_pdf
from .forms import AppointmentForm
from .reminders import reminder_display
from .whatsapp import send_reminder, send_text
from . import ml

class ClinicFlowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("doctor", password="StrongTestPass486!")

    def test_private_pages_require_login_and_create_appointment(self):
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
        self.client.force_login(self.user)
        response = self.client.post(reverse("patient_new"), {"full_name": "Ana Prueba", "dni": "12345678", "age": "35", "district": "Lima", "phone_country": "+51", "phone": "987654321", "whatsapp_opt_in": "on"})
        self.assertEqual(response.status_code, 302)
        patient = Patient.objects.get(full_name="Ana Prueba")
        self.assertEqual(patient.phone, "+51987654321")
        date = timezone.localtime(timezone.now() + timedelta(days=3)).replace(hour=10, minute=0)
        response = self.client.post(reverse("appointment_new"), {
            "patient": patient.pk, "starts_at_0": date.strftime("%Y-%m-%d"), "starts_at_1": "10:00",
            "reason": "Control", "status": Appointment.SCHEDULED,
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Appointment.objects.count(), 1)
        self.assertContains(self.client.get(reverse("appointments")), "Ana Prueba")

    def test_new_appointment_saves_probability_and_risk_level(self):
        self.client.force_login(self.user)
        patient = Patient.objects.create(full_name="Paciente Riesgo", dni="12345678", age=35,
                                         district="Lince", registered_sex=Patient.FEMALE)
        starts = timezone.localtime(timezone.now() + timedelta(days=4)).replace(hour=11, minute=0)
        prediction = {"probability": .78, "level": "Alto", "source": "modelo_inasistencia"}
        with patch("clinic.views.appointment_prediction", return_value=prediction):
            response = self.client.post(reverse("appointment_new"), {
                "patient": patient.pk, "starts_at_0": starts.strftime("%Y-%m-%d"), "starts_at_1": "11:00",
                "reason": "Control", "booking_channel": Appointment.IN_PERSON, "status": Appointment.SCHEDULED,
            })
        self.assertEqual(response.status_code, 302)
        appointment = Appointment.objects.get(patient=patient)
        self.assertEqual(appointment.risk_probability, .78)
        self.assertEqual(appointment.risk_level, "Alto")
        self.assertEqual(appointment.risk_source, "modelo_inasistencia")

    def test_upload_rejects_invalid_history_without_storing_patient(self):
        self.client.force_login(self.user)
        content = ("edad,distrito,zona_lima,sexo_registrado,paciente_nuevo,citas_previas,inasistencias_previas,dias_anticipacion,dia_semana,canal_reserva\n"
                   "35,Lince,Centro,femenino,0,1,2,7,Lunes,Presencial\n").encode()
        file = SimpleUploadedFile("citas.csv", content, content_type="text/csv")
        with patch("clinic.views.model_info", return_value={"source": "modelo_inasistencia"}), patch("clinic.views.predict") as predicted:
            response = self.client.post(reverse("predictions"), {"file": file})
        self.assertContains(response, "no pueden superar")
        predicted.assert_not_called()
        self.assertEqual(Patient.objects.count(), 0)

    def test_excel_columns_are_read_without_creating_patients(self):
        book = Workbook()
        sheet = book.active
        sheet.append(["nombre", "fecha_cita", "fecha_reserva", "faltas_previas", "visitas_previas"])
        sheet.append(["Ana", "2026-10-10 10:00", "2026-10-01 09:00", 1, 3])
        output = BytesIO()
        book.save(output)
        file = SimpleUploadedFile("citas.xlsx", output.getvalue())
        rows = read_rows(file)
        name, _, _, missed, visits = parse_row(rows[0])
        self.assertEqual((name, missed, visits), ("Ana", 1, 3))
        self.assertEqual(Patient.objects.count(), 0)

    def test_dashboard_week_keeps_selected_weekday_when_navigating(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard"), {"day": "2026-10-07"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["selected_day"], date(2026, 10, 7))
        self.assertEqual(response.context["previous_week"], date(2026, 9, 30))
        self.assertEqual(response.context["next_week"], date(2026, 10, 14))
        self.assertEqual(len(response.context["chart_days"]), 7)
        self.assertEqual(response.context["week_missed_rate"], 0)
        self.assertContains(response, "Agenda de citas")
        self.assertContains(response, "Resumen de citas")

    def test_dashboard_shows_saved_appointment_risk(self):
        self.client.force_login(self.user)
        selected = date(2026, 10, 7)
        patient = Patient.objects.create(full_name="Paciente con riesgo")
        Appointment.objects.create(
            patient=patient,
            starts_at=timezone.make_aware(datetime(2026, 10, 7, 10, 0)),
            risk_probability=.78,
            risk_level="Alto",
            risk_source="modelo_inasistencia",
        )
        response = self.client.get(reverse("dashboard"), {"day": selected.isoformat()})
        self.assertContains(response, "Riesgo Alto · 78%")

    @patch.dict("os.environ", {"REMINDER_HOURS_BEFORE": "24"})
    def test_reminder_schedule_and_admin_status(self):
        self.client.force_login(self.user)
        patient = Patient.objects.create(full_name="Ana", phone="+51987654321", whatsapp_opt_in=True)
        now = timezone.now()
        appointment = Appointment.objects.create(patient=patient, starts_at=now + timedelta(days=3))

        status = reminder_display(appointment, now=now)
        self.assertEqual(status["label"], "Programado")
        self.assertEqual(status["at"], appointment.starts_at - timedelta(hours=24))
        self.assertContains(self.client.get(reverse("appointments")), "Recordatorio")
        self.assertContains(self.client.get(reverse("appointment_edit", args=[appointment.pk])), "Programado")

        appointment.starts_at = now + timedelta(hours=3)
        self.assertEqual(reminder_display(appointment, now=now)["label"], "Pendiente de envío")
        appointment.reminder_sent_at = now
        self.assertEqual(reminder_display(appointment, now=now)["label"], "Envío aceptado")
        appointment.reminder_sent_at = None
        appointment.reminder_error = "Error de red"
        self.assertEqual(reminder_display(appointment, now=now)["label"], "Error de envío")
        appointment.reminder_error = ""
        patient.whatsapp_opt_in = False
        self.assertEqual(reminder_display(appointment, now=now)["label"], "Sin autorización")

    @patch("clinic.management.commands.run_reminders.connection", return_value="open")
    @patch("clinic.management.commands.run_reminders.send_reminder", return_value="message-123")
    def test_reminder_requires_consent_and_is_claimed_once(self, send, connected):
        consented = Patient.objects.create(full_name="Ana", phone="+51987654321", whatsapp_opt_in=True)
        no_consent = Patient.objects.create(full_name="Beto", phone="+51987654322", whatsapp_opt_in=False)
        starts = timezone.now() + timedelta(hours=3)
        first = Appointment.objects.create(patient=consented, starts_at=starts)
        Appointment.objects.create(patient=no_consent, starts_at=starts + timedelta(minutes=30))
        with patch.dict("os.environ", {"EVOLUTION_API_KEY": "test-key"}):
            call_command("run_reminders", "--once")
            call_command("run_reminders", "--once")
        first.refresh_from_db()
        self.assertEqual(send.call_count, 1)
        self.assertEqual(first.reminder_attempts, 1)
        self.assertEqual(first.reminder_message_id, "message-123")

    @patch("clinic.whatsapp.requests.post")
    def test_evolution_adapter_sends_only_name_and_date(self, post):
        patient = Patient.objects.create(full_name="Ana", phone="+51987654321", whatsapp_opt_in=True)
        appointment = Appointment.objects.create(patient=patient, starts_at=timezone.now() + timedelta(days=1))
        post.return_value.json.return_value = {"key": {"id": "message-456"}}
        with patch.dict("os.environ", {"EVOLUTION_API_KEY": "test-key", "EVOLUTION_INSTANCE": "oftalvista"}):
            self.assertEqual(send_reminder(appointment), "message-456")
        args, kwargs = post.call_args
        self.assertIn("/message/sendText/oftalvista", args[0])
        self.assertEqual(kwargs["json"]["number"], "51987654321")
        self.assertNotIn("motivo", kwargs["json"]["text"].lower())

    @patch("clinic.whatsapp.requests.post")
    def test_evolution_adapter_rejects_ambiguous_success_without_message_id(self, post):
        post.return_value.json.return_value = {"status": "PENDING"}
        with patch.dict("os.environ", {"EVOLUTION_API_KEY": "test-key", "EVOLUTION_INSTANCE": "oftalvista"}):
            with self.assertRaisesRegex(ValueError, "identificador"):
                send_text("+51987654321", "Mensaje de prueba")

    @patch("clinic.management.commands.run_reminders.connection", return_value="close")
    @patch("clinic.management.commands.run_reminders.send_reminder")
    def test_disconnected_whatsapp_does_not_consume_reminder(self, send, connected):
        patient = Patient.objects.create(full_name="Ana", phone="+51987654321", whatsapp_opt_in=True)
        appointment = Appointment.objects.create(patient=patient, starts_at=timezone.now() + timedelta(hours=3))
        with patch.dict("os.environ", {"EVOLUTION_API_KEY": "test-key"}):
            call_command("run_reminders", "--once")
        appointment.refresh_from_db()
        self.assertEqual(appointment.reminder_attempts, 0)
        send.assert_not_called()

    def test_appointment_search_matches_separate_name_words_and_phone(self):
        self.client.force_login(self.user)
        selected = Patient.objects.create(full_name="Luis Ángel Palomino Díaz", phone="+51987654321")
        other = Patient.objects.create(full_name="Luis Rivera", phone="+51987654322")
        expected = Appointment.objects.create(patient=selected, starts_at=timezone.now() + timedelta(days=2))
        Appointment.objects.create(patient=other, starts_at=timezone.now() + timedelta(days=3))

        for query in ("luis PALOMINO", "PALOMINO luis", "luis 54321"):
            with self.subTest(query=query):
                response = self.client.get(reverse("appointments"), {"q": query})
                self.assertEqual(list(response.context["appointments"]), [expected])
                self.assertContains(response, "Luis Ángel Palomino Díaz")
        response = self.client.get(reverse("appointments"), {"q": "luis PALOMINO", "status": Appointment.ATTENDED})
        self.assertEqual(list(response.context["appointments"]), [])

    def test_patient_search_matches_non_adjacent_name_words(self):
        self.client.force_login(self.user)
        selected = Patient.objects.create(full_name="Luis Ángel Palomino Díaz", phone="+51987654321")
        Patient.objects.create(full_name="Luis Rivera", phone="+51987654322")
        response = self.client.get(reverse("patients"), {"q": "luis PALOMINO"})
        self.assertEqual(list(response.context["patients"]), [selected])

    def test_patient_pagination_preserves_search(self):
        self.client.force_login(self.user)
        Patient.objects.bulk_create([Patient(full_name=f"Paciente prueba {i:03}") for i in range(105)])
        first = self.client.get(reverse("patients"), {"q": "Paciente prueba"})
        second = self.client.get(reverse("patients"), {"q": "Paciente prueba", "page": 2})
        self.assertEqual(len(first.context["patients"]), 100)
        self.assertEqual(len(second.context["patients"]), 5)
        self.assertContains(first, "page=2")
        self.assertContains(second, "Página 2 de 2")
        self.assertContains(second, "q=Paciente+prueba")

    def test_appointment_pagination_preserves_filters(self):
        self.client.force_login(self.user)
        patient = Patient.objects.create(full_name="Paciente prueba")
        Appointment.objects.bulk_create([Appointment(patient=patient, starts_at=timezone.now(), status=Appointment.ATTENDED) for _ in range(105)])
        first = self.client.get(reverse("appointments"), {"q": "Paciente", "status": "attended"})
        second = self.client.get(reverse("appointments"), {"q": "Paciente", "status": "attended", "page": 2})
        self.assertEqual(len(first.context['appointments']), 100)
        self.assertEqual(len(second.context['appointments']), 5)
        self.assertContains(first, 'page=2')
        self.assertContains(second, 'status=attended')
        self.assertContains(second, 'Página 2 de 2')

    def test_appointment_date_range_includes_endpoints_and_status(self):
        self.client.force_login(self.user)
        patient = Patient.objects.create(full_name="Paciente ejemplo")
        base = timezone.localdate() - timedelta(days=10)
        entries = []
        for offset in range(4):
            moment = timezone.now() - timedelta(days=10-offset)
            entries.append(Appointment.objects.create(patient=patient, starts_at=moment, status=Appointment.ATTENDED if offset != 2 else Appointment.MISSED))
        response = self.client.get(reverse('appointments'), {'date_from': base.isoformat(), 'date_to': (base+timedelta(days=2)).isoformat(), 'status': 'attended'})
        self.assertEqual(set(response.context['appointments']), set(entries[:2]))
        invalid = self.client.get(reverse('appointments'), {'date_from': (base+timedelta(days=2)).isoformat(), 'date_to': base.isoformat()})
        self.assertEqual(invalid.context['result_count'], 0)
        self.assertContains(invalid, 'La fecha inicial no puede ser posterior')

    def test_prediction_period_filters_and_pagination(self):
        self.client.force_login(self.user)
        patient = Patient.objects.create(full_name='Paciente ejemplo')
        past = Appointment.objects.create(patient=patient, starts_at=timezone.now()-timedelta(days=2), status=Appointment.ATTENDED, risk_probability=.4, risk_level='Medio', risk_source='retrospectivo')
        upcoming = Appointment.objects.create(patient=patient, starts_at=timezone.now()+timedelta(days=2), status=Appointment.SCHEDULED, risk_probability=.3, risk_level='Medio', risk_source='modelo_inasistencia')
        all_results = self.client.get(reverse('predictions'))
        self.assertEqual(set(all_results.context['recent_predictions']), {past, upcoming})
        future = self.client.get(reverse('predictions'), {'period': 'upcoming'})
        self.assertEqual(list(future.context['recent_predictions']), [upcoming])
        today = self.client.get(reverse('predictions'), {'period': 'today'})
        self.assertEqual(len(today.context['recent_predictions']), 0)
        self.assertContains(today, 'No hay estimaciones para este filtro')

class MachineLearningIntegrationTests(TestCase):
    class ExampleModel:
        classes_ = [0, 1]
        feature_names_in_ = ml.MODEL_FEATURES

        def __init__(self):
            self.frame = None

        def predict_proba(self, frame):
            self.frame = frame
            return [[0.22, 0.78]]

    def test_prediction_uses_exact_columns_and_returns_expected_structure(self):
        values = {"edad": 35, "distrito": "Lince", "zona_lima": "Centro", "sexo_registrado": "femenino",
                  "paciente_nuevo": 1, "citas_previas": 0, "inasistencias_previas": 0,
                  "dias_anticipacion": 7, "dia_semana": "Lunes", "canal_reserva": "Presencial"}
        model = self.ExampleModel()
        with tempfile.NamedTemporaryFile() as artifact, patch.object(ml, "MODEL_PATH", Path(artifact.name)), patch("clinic.ml.joblib.load", return_value=model):
            result = ml.predict(values)
        self.assertEqual(list(model.frame.columns), ml.MODEL_FEATURES)
        self.assertEqual(result["probabilidad_inasistencia"], .78)
        self.assertEqual(result["nivel_riesgo"], "alto")
        self.assertNotIn("nombre", model.frame.columns)
        self.assertNotIn("dni", model.frame.columns)

    def test_appointment_features_do_not_include_identifiers_or_clinical_data(self):
        patient = Patient.objects.create(full_name="Paciente Prueba", age=42, district="Jesús María", registered_sex=Patient.FEMALE)
        appointment = Appointment.objects.create(patient=patient, starts_at=timezone.now() + timedelta(days=5))
        values = ml.appointment_features(appointment)
        self.assertEqual(list(values), ml.MODEL_FEATURES)
        self.assertEqual(values["distrito"], "Jesus Maria")
        self.assertEqual(values["zona_lima"], "Centro")
        self.assertTrue(values["paciente_nuevo"])

    def test_missing_or_unknown_administrative_data_does_not_break_appointment(self):
        patient = Patient.objects.create(full_name="Paciente Incompleto")
        appointment = Appointment.objects.create(patient=patient, starts_at=timezone.now() + timedelta(days=2))
        self.assertIsNone(ml.appointment_prediction(appointment))

    def test_imported_history_combines_with_later_appointments(self):
        patient = Patient.objects.create(full_name="Paciente Ejemplo", age=42, district="Lince", registered_sex=Patient.FEMALE)
        anchor = Appointment.objects.create(patient=patient, starts_at=timezone.now()-timedelta(days=10), status=Appointment.MISSED, imported_prior_appointments=3, imported_prior_missed=1)
        later = Appointment.objects.create(patient=patient, starts_at=timezone.now()+timedelta(days=1))
        self.assertEqual(ml.appointment_features(anchor)['citas_previas'], 3)
        values = ml.appointment_features(later)
        self.assertEqual(values['citas_previas'], 4)
        self.assertEqual(values['inasistencias_previas'], 2)


@skip("El asistente conversacional está desactivado; solo se envían recordatorios.")
class WhatsAppBookingBotTests(TestCase):
    def setUp(self):
        self.token = "a" * 40
        self.env = patch.dict("os.environ", {"WHATSAPP_WEBHOOK_TOKEN": self.token, "EVOLUTION_INSTANCE": "oftalvista"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.send = patch("clinic.views.send_text", return_value="reply-accepted")
        self.mock_send = self.send.start()
        self.addCleanup(self.send.stop)
        self.day = timezone.localdate() + timedelta(days=3)
        while self.day.weekday() == 6:
            self.day += timedelta(days=1)
        self.phone = "+51987654321"
        self.message_count = 0

    def webhook(self, body, **changes):
        import json
        self.message_count += 1
        payload = {"event": "messages.upsert", "instance": "oftalvista", "data": {
            "key": {"remoteJid": self.phone[1:] + "@s.whatsapp.net", "fromMe": False,
                    "id": f"incoming-{self.message_count}"}, "message": {"conversation": body}}}
        for path, value in changes.items():
            target = payload
            parts = path.split(".")
            for part in parts[:-1]:
                target = target[part]
            target[parts[-1]] = value
        response = self.client.post(reverse("whatsapp_webhook"), data=json.dumps(payload),
                                    content_type="application/json", HTTP_X_OFTALVISTA_WEBHOOK_TOKEN=self.token)
        return response, payload

    def start_flow(self):
        self.webhook("Hola, quiero agendar una cita")
        self.webhook("Ana Prueba")
        self.webhook(self.day.strftime("%d/%m/%Y"))
        self.webhook("10:00")
        self.webhook("Control visual")

    def test_requires_private_token_and_ignores_outbound_and_group(self):
        import json
        response = self.client.post(reverse("whatsapp_webhook"), data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 403)
        response, _ = self.webhook("cita", **{"data.key.fromMe": True})
        self.assertEqual(response.status_code, 200)
        self.webhook("cita", **{"data.key.remoteJid": "123456789@g.us", "sender": self.phone[1:] + "@s.whatsapp.net"})
        self.assertEqual(self.mock_send.call_count, 0)
        self.assertEqual(Patient.objects.count(), 0)

    def test_missing_direction_is_rejected_and_recorded(self):
        response, _ = self.webhook("cita", **{"data.key.fromMe": None})
        self.assertEqual(response.status_code, 400)
        self.mock_send.assert_not_called()
        self.assertEqual(WhatsAppEventLog.objects.get().code, WhatsAppEventLog.MALFORMED_PAYLOAD)

    def test_lid_contact_uses_verified_alternative_jid(self):
        from .models import BookingConversation, InboundWhatsAppMessage
        response, _ = self.webhook("cita", **{
            "data.key.remoteJid": "198827407581197@lid",
            "data.key.remoteJidAlt": self.phone[1:] + "@s.whatsapp.net",
            "sender": "51900000000@s.whatsapp.net",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(BookingConversation.objects.get().phone, self.phone)
        self.assertEqual(InboundWhatsAppMessage.objects.count(), 1)
        self.assertEqual(self.mock_send.call_args.args[0], "198827407581197@lid")

    def test_lid_contact_does_not_use_connected_sender_as_patient(self):
        from .models import BookingConversation, InboundWhatsAppMessage
        response, _ = self.webhook("cita", **{
            "data.key.remoteJid": "198827407581197@lid",
            "sender": self.phone[1:] + "@s.whatsapp.net",
        })
        self.assertEqual(response.status_code, 200)
        conversation = BookingConversation.objects.get()
        self.assertIsNone(conversation.phone)
        self.assertEqual(conversation.step, "phone")
        self.assertEqual(conversation.remote_jid, "198827407581197@lid")
        self.assertEqual(InboundWhatsAppMessage.objects.count(), 1)
        self.assertEqual(self.mock_send.call_args.args[0], "198827407581197@lid")

    def test_lid_contact_can_supply_phone_without_changing_reply_chat(self):
        from .models import BookingConversation, InboundWhatsAppMessage
        response, _ = self.webhook("cita", **{
            "data.key.remoteJid": "198827407581197@lid",
            "sender": "usuario_publico@lid",
        })
        self.assertEqual(response.status_code, 200)
        response, _ = self.webhook(self.phone, **{
            "data.key.remoteJid": "198827407581197@lid",
            "sender": "otro_valor@lid",
        })
        self.assertEqual(response.status_code, 200)
        conversation = BookingConversation.objects.get()
        self.assertEqual(conversation.phone, self.phone)
        self.assertEqual(conversation.step, "name")
        self.assertEqual(InboundWhatsAppMessage.objects.count(), 2)
        self.assertEqual([call.args[0] for call in self.mock_send.call_args_list],
                         ["198827407581197@lid", "198827407581197@lid"])

    def test_large_media_metadata_is_classified_after_parsing(self):
        response, _ = self.webhook("ignored", **{
            "data.message": {"stickerMessage": {"url": "x" * 20000}},
        })
        self.assertEqual(response.status_code, 200)
        self.mock_send.assert_not_called()
        event = WhatsAppEventLog.objects.get()
        self.assertEqual(event.code, WhatsAppEventLog.UNSUPPORTED_CONTENT)
        self.assertIn("sticker", event.summary)

    def test_ephemeral_text_is_unwrapped_and_answered(self):
        response, _ = self.webhook("cita", **{
            "data.message": {"ephemeralMessage": {"message": {"extendedTextMessage": {"text": "cita"}}}},
        })
        self.assertEqual(response.status_code, 200)
        self.mock_send.assert_called_once()
        self.assertEqual(WhatsAppEventLog.objects.get().code, WhatsAppEventLog.REPLY_ACCEPTED)

    def test_button_and_list_responses_are_supported(self):
        self.webhook("ignored", **{
            "data.message": {"buttonsResponseMessage": {"selectedDisplayText": "cita"}},
        })
        self.webhook("ignored", **{
            "data.message": {"listResponseMessage": {"singleSelectReply": {"selectedRowId": "cancelar"}}},
        })
        self.assertEqual(self.mock_send.call_count, 2)
        self.assertEqual(WhatsAppEventLog.objects.filter(code=WhatsAppEventLog.REPLY_ACCEPTED).count(), 2)

    def test_new_patient_is_created_only_after_confirmation_without_opt_in(self):
        from .models import BookingConversation, InboundWhatsAppMessage
        self.start_flow()
        self.assertEqual(Patient.objects.count(), 0)
        self.assertEqual(Appointment.objects.count(), 0)
        self.webhook("no")
        self.assertEqual(Appointment.objects.count(), 0)
        self.webhook("confirmar")
        appointment = Appointment.objects.select_related("patient").get()
        self.assertEqual(appointment.patient.full_name, "Ana Prueba")
        self.assertFalse(appointment.patient.whatsapp_opt_in)
        self.assertEqual(appointment.reason, "Control visual")
        self.assertEqual(BookingConversation.objects.get().step, "idle")
        self.assertEqual(InboundWhatsAppMessage.objects.count(), 7)
        self.assertTrue(all(record.reply_accepted_at for record in InboundWhatsAppMessage.objects.all()))

    def test_existing_patient_is_reused_and_consent_is_explicit(self):
        patient = Patient.objects.create(full_name="Ana Prueba", phone=self.phone, whatsapp_opt_in=False)
        self.start_flow()
        self.webhook("sí")
        self.webhook("confirmar")
        patient.refresh_from_db()
        self.assertEqual(Patient.objects.count(), 1)
        self.assertEqual(Appointment.objects.get().patient, patient)
        self.assertTrue(patient.whatsapp_opt_in)

    def test_shared_phone_creates_a_new_patient_only_after_confirmation(self):
        other = Patient.objects.create(full_name="Otra Persona", phone=self.phone, whatsapp_opt_in=True)
        self.webhook("Necesito una consulta")
        self.webhook("Ana Prueba")
        self.assertIn("crearé al confirmar", self.mock_send.call_args.args[1])
        self.assertEqual(Appointment.objects.count(), 0)
        self.webhook(self.day.strftime("%d/%m/%Y"))
        self.webhook("10:00")
        self.webhook("Control visual")
        self.webhook("no")
        self.assertEqual(Patient.objects.count(), 1)
        self.webhook("confirmar")
        self.assertEqual(Patient.objects.count(), 2)
        appointment = Appointment.objects.select_related("patient").get()
        self.assertEqual(appointment.patient.full_name, "Ana Prueba")
        self.assertEqual(appointment.patient.phone, self.phone)
        self.assertFalse(appointment.patient.whatsapp_opt_in)
        other.refresh_from_db()
        self.assertTrue(other.whatsapp_opt_in)

    def test_shared_phone_reuses_only_the_exact_name(self):
        Patient.objects.create(full_name="Otra Persona", phone=self.phone)
        same_person = Patient.objects.create(full_name="Ána Prueba", phone=self.phone)
        self.start_flow()
        self.webhook("sí")
        self.webhook("confirmar")
        self.assertEqual(Patient.objects.count(), 2)
        self.assertEqual(Appointment.objects.get().patient, same_person)

    def test_duplicate_matching_names_require_reception(self):
        Patient.objects.create(full_name="Ana Prueba", phone=self.phone)
        Patient.objects.create(full_name="Ána Prueba", phone=self.phone)
        self.webhook("cita")
        self.webhook("Ana Prueba")
        self.assertIn("recepción", self.mock_send.call_args.args[1])
        self.assertEqual(Patient.objects.count(), 2)
        self.assertEqual(Appointment.objects.count(), 0)

    def test_occupied_hour_suggests_alternatives_and_database_prevents_double_booking(self):
        from django.db import IntegrityError, transaction
        patient = Patient.objects.create(full_name="Otra Persona")
        starts = timezone.make_aware(datetime.combine(self.day, datetime.min.time().replace(hour=10)))
        Appointment.objects.create(patient=patient, starts_at=starts)
        self.webhook("cita")
        self.webhook("Ana Prueba")
        self.webhook(self.day.strftime("%d/%m/%Y"))
        self.webhook("10:00")
        self.assertIn("ocupada", self.mock_send.call_args.args[1])
        self.webhook("10:30")
        self.webhook("Control visual")
        self.webhook("no")
        self.webhook("confirmar")
        self.assertEqual(Appointment.objects.count(), 2)
        Appointment.objects.create(patient=patient, starts_at=starts)
        self.assertEqual(Appointment.objects.filter(starts_at=starts).count(), 2)

    def test_duplicate_event_is_processed_and_answered_once(self):
        import json
        response, payload = self.webhook("cita")
        self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse("whatsapp_webhook"), data=json.dumps(payload),
                                    content_type="application/json", HTTP_X_OFTALVISTA_WEBHOOK_TOKEN=self.token)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.mock_send.call_count, 1)
        self.assertTrue(WhatsAppEventLog.objects.filter(code=WhatsAppEventLog.DUPLICATE).exists())

    def test_delivery_failure_is_visible_without_retrying_or_rebooking(self):
        from .models import InboundWhatsAppMessage
        self.mock_send.side_effect = requests.Timeout()
        self.webhook("cita")
        record = InboundWhatsAppMessage.objects.get()
        self.assertTrue(record.reply_error)
        self.assertEqual(self.mock_send.call_count, 1)
        event = WhatsAppEventLog.objects.get()
        self.assertEqual(event.code, WhatsAppEventLog.REPLY_FAILED)
        self.assertEqual(event.error_type, "Timeout")
        self.assertNotIn(self.phone, event.summary)

    def test_hour_taken_before_confirmation_does_not_create_patient(self):
        self.start_flow()
        self.webhook("sí")
        other = Patient.objects.create(full_name="Otra Persona")
        starts = timezone.make_aware(datetime.combine(self.day, datetime.min.time().replace(hour=10)))
        Appointment.objects.create(patient=other, starts_at=starts)
        self.webhook("confirmar")
        self.assertIn("acaba de ocuparse", self.mock_send.call_args.args[1])
        self.assertEqual(Patient.objects.count(), 1)
        self.assertEqual(Appointment.objects.count(), 1)

    def test_no_withdraws_existing_reminder_consent(self):
        patient = Patient.objects.create(full_name="Ana Prueba", phone=self.phone, whatsapp_opt_in=True)
        self.start_flow()
        self.webhook("no")
        self.webhook("confirmar")
        patient.refresh_from_db()
        self.assertFalse(patient.whatsapp_opt_in)

    def test_bot_accepts_closing_time_and_records_a_brief_reason(self):
        from .booking_bot import allowed_slot
        closing = timezone.make_aware(datetime.combine(self.day, datetime.min.time().replace(hour=18)))
        self.assertTrue(allowed_slot(closing))

    def test_bot_reason_can_be_omitted(self):
        self.webhook("cita")
        self.webhook("Ana Prueba")
        self.webhook(self.day.strftime("%d/%m/%Y"))
        self.webhook("10:00")
        self.webhook("omitir")
        self.webhook("no")
        self.webhook("confirmar")
        self.assertEqual(Appointment.objects.get().reason, "")

    def test_cancel_stops_without_creating_records(self):
        self.webhook("quiero reservar")
        self.webhook("Ana Prueba")
        self.webhook("cancelar")
        self.assertEqual(Patient.objects.count(), 0)
        self.assertEqual(Appointment.objects.count(), 0)

    def test_non_text_and_unrelated_events_are_ignored(self):
        response, _ = self.webhook("cita", **{"event": "messages.update"})
        self.assertEqual(response.status_code, 200)
        response, _ = self.webhook("cita", **{"data.message": {"imageMessage": {"caption": "cita"}}})
        self.assertEqual(response.status_code, 200)
        self.mock_send.assert_not_called()
        self.assertTrue(WhatsAppEventLog.objects.filter(code=WhatsAppEventLog.IGNORED_EVENT).exists())
        unsupported = WhatsAppEventLog.objects.get(code=WhatsAppEventLog.UNSUPPORTED_CONTENT)
        self.assertIn("imagen", unsupported.summary)
        self.assertNotIn("cita", unsupported.summary)

    @patch("clinic.whatsapp.requests.post")
    def test_webhook_setup_uses_private_header_and_only_inbound_event(self, post):
        from .whatsapp import configure_webhook
        post.return_value.raise_for_status.return_value = None
        with patch.dict("os.environ", {"EVOLUTION_API_KEY": "test-key", "WHATSAPP_WEBHOOK_TOKEN": self.token,
                                    "WHATSAPP_WEBHOOK_URL": "http://web:8000/whatsapp/webhook/"}):
            configure_webhook()
        args, kwargs = post.call_args
        self.assertIn("/webhook/set/oftalvista", args[0])
        self.assertTrue(kwargs["json"]["webhook"]["enabled"])
        self.assertEqual(kwargs["json"]["webhook"]["events"], ["MESSAGES_UPSERT"])
        self.assertEqual(kwargs["json"]["webhook"]["headers"]["X-Oftalvista-Webhook-Token"], self.token)
        with patch.dict("os.environ", {"EVOLUTION_API_KEY": "test-key", "WHATSAPP_WEBHOOK_TOKEN": self.token}):
            configure_webhook(enabled=False)
        self.assertFalse(post.call_args.kwargs["json"]["webhook"]["enabled"])

    @patch("clinic.views.webhook_status", return_value=True)
    @patch("clinic.views.connection", return_value="open")
    def test_whatsapp_page_shows_active_bot(self, connected, active):
        user = get_user_model().objects.create_user("reception", password="StrongTestPass486!", is_staff=True)
        self.client.force_login(user)
        response = self.client.get(reverse("whatsapp_connection"))
        self.assertContains(response, "Bot encendido")
        self.assertContains(response, "Apagar bot")
        self.assertContains(response, "Conectado")

    @patch("clinic.views.configure_webhook")
    @patch("clinic.views.webhook_status", return_value=True)
    @patch("clinic.views.connection", return_value="open")
    def test_only_staff_can_pause_bot(self, connected, active, configure):
        user = get_user_model().objects.create_user("reception", password="StrongTestPass486!", is_staff=False)
        self.client.force_login(user)
        response = self.client.post(reverse("whatsapp_connection"), {"action": "deactivate_bot"})
        self.assertEqual(response.status_code, 403)
        configure.assert_not_called()
        user.is_staff = True
        user.save(update_fields=["is_staff"])
        response = self.client.post(reverse("whatsapp_connection"), {"action": "deactivate_bot"})
        self.assertEqual(response.status_code, 200)
        configure.assert_called_once_with(enabled=False)

    @patch("clinic.views.configure_webhook")
    @patch("clinic.views.webhook_status", return_value=False)
    @patch("clinic.views.connection", return_value="open")
    def test_staff_can_turn_bot_on(self, connected, inactive, configure):
        user = get_user_model().objects.create_user("reception", password="StrongTestPass486!", is_staff=True)
        self.client.force_login(user)
        self.assertContains(self.client.get(reverse("whatsapp_connection")), "Encender bot")
        response = self.client.post(reverse("whatsapp_connection"), {"action": "activate_bot"})
        self.assertEqual(response.status_code, 200)
        configure.assert_called_once_with()

class WhatsAppRemindersOnlyTests(TestCase):
    @patch('clinic.views.send_text')
    def test_incoming_message_is_ignored(self, send):
        response = self.client.post(reverse('whatsapp_webhook'), data='{}', content_type='application/json')
        self.assertEqual(response.status_code, 204)
        send.assert_not_called()
        self.assertEqual(Patient.objects.count(), 0)
        self.assertEqual(Appointment.objects.count(), 0)

    @patch('clinic.views.configure_webhook')
    @patch('clinic.views.connection', return_value='open')
    def test_bot_cannot_be_reactivated(self, connected, configure):
        user = get_user_model().objects.create_user('staff', password='StrongTestPass486!', is_staff=True)
        self.client.force_login(user)
        self.assertContains(self.client.get(reverse('whatsapp_connection')), 'asistente conversacional está desactivado')
        self.assertEqual(self.client.post(reverse('whatsapp_connection'), {'action': 'activate_bot'}).status_code, 403)
        configure.assert_not_called()

    @patch('clinic.whatsapp.requests.post')
    def test_revoked_consent_is_checked_again_before_sending(self, post):
        patient = Patient.objects.create(full_name='Paciente prueba', phone='+51987654321', whatsapp_opt_in=True)
        appointment = Appointment.objects.create(patient=patient, starts_at=timezone.now()+timedelta(hours=2))
        Patient.objects.filter(pk=patient.pk).update(whatsapp_opt_in=False)
        with patch.dict('os.environ', {'EVOLUTION_API_KEY': 'test-key'}):
            from clinic.whatsapp import WhatsAppConfigurationError
            with self.assertRaises(WhatsAppConfigurationError):
                send_reminder(appointment)
        post.assert_not_called()

class AdministrationModulesTests(TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)
        self.addCleanup(self.media_directory.cleanup)
        self.regular = get_user_model().objects.create_user("regular", password="StrongTestPass486!")
        self.admin = get_user_model().objects.create_superuser("operations", "operations@example.test", "StrongTestPass486!")

    def test_modules_require_explicit_permissions(self):
        self.client.force_login(self.regular)
        for name in ("print_queue", "print_job_new", "revenue_entries", "revenue_entry_new", "activity_logs"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_print_queue_validates_pdf_and_tracks_state(self):
        self.client.force_login(self.admin)
        invalid = SimpleUploadedFile("not-a-pdf.pdf", b"not a pdf", content_type="application/pdf")
        response = self.client.post(reverse("print_job_new"), {
            "title": "Documento de prueba", "target_floor": "3", "document": invalid,
        })
        self.assertContains(response, "PDF válido")
        valid = SimpleUploadedFile("document.pdf", b"%PDF-1.4\n%%EOF", content_type="application/pdf")
        response = self.client.post(reverse("print_job_new"), {
            "title": "Documento de prueba", "target_floor": "3", "document": valid,
        })
        self.assertRedirects(response, reverse("print_queue"))
        job = PrintJob.objects.get()
        self.assertEqual(job.status, PrintJob.PENDING)
        self.client.post(reverse("print_job_action", args=[job.pk]), {"action": "start"})
        job.refresh_from_db()
        self.assertEqual(job.status, PrintJob.PRINTING)
        self.client.post(reverse("print_job_action", args=[job.pk]), {"action": "complete"})
        job.refresh_from_db()
        self.assertEqual(job.status, PrintJob.PRINTED)
        self.assertGreaterEqual(ActivityLog.objects.filter(object_type="printjob").count(), 3)

    def test_revenue_entry_is_recorded_and_audited(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("revenue_entry_new"), {
            "occurred_on": "2026-09-18", "concept": "Consulta", "amount": "120.50",
            "payment_method": RevenueEntry.CASH,
        })
        self.assertRedirects(response, reverse("revenue_entries"))
        self.assertEqual(RevenueEntry.objects.get().amount, Decimal("120.50"))
        self.assertContains(self.client.get(reverse("activity_logs")), "Ingreso registrado")

    def test_clinical_document_pdf_has_valid_pdf_header(self):
        patient = Patient(full_name="Paciente PDF")
        document = ClinicalDocument(
            document_number="DOC-000001", patient=patient, document_type=ClinicalDocument.EXAMS,
            payload={"exam_type": "OCT macular", "indication": "Control de mácula", "priority": "Normal"},
            created_by=self.admin,
        )
        self.assertTrue(build_pdf(document).startswith(b"%PDF-"))

    def test_clinical_document_uses_readable_download_filename_for_every_type(self):
        patient = Patient.objects.create(full_name="Daniel Infante")
        appointment = Appointment.objects.create(patient=patient, starts_at=timezone.now())
        for document_type, _label in ClinicalDocument.TYPE_CHOICES:
            document = ClinicalDocument.objects.create(patient=patient, appointment=appointment, document_type=document_type)
            self.assertRegex(document.download_filename, r"^Daniel_Infante_[A-Za-z]+_\d{8}\.pdf$")

    def test_medication_document_accepts_multiple_medications(self):
        self.client.force_login(self.admin)
        patient = Patient.objects.create(full_name="Paciente Medicacion")
        appointment = Appointment.objects.create(patient=patient, starts_at=timezone.now())
        response = self.client.post(reverse("clinical_documents", args=[appointment.pk]), {
            "document_type": ClinicalDocument.MEDICATIONS, "medication": ["Gota A", "Gota B"],
            "presentation": ["0,5 %", "1 %"], "dose": ["1 gota", "2 gotas"],
            "frequency": ["Cada 8 horas", "Cada 12 horas"], "duration": ["7 dias", "5 dias"],
            "route": ["Oftalmica", "Oftalmica"], "instructions": "Conservar refrigerado.",
            "warnings": "No compartir el frasco.", "action": "generate",
        })
        self.assertRedirects(response, reverse("clinical_documents", args=[appointment.pk]) + "?type=medications")
        document = ClinicalDocument.objects.get(appointment=appointment)
        self.assertEqual([item["medication"] for item in document.payload["medications"]], ["Gota A", "Gota B"])
        with document.pdf.open("rb") as pdf:
            self.assertTrue(pdf.read().startswith(b"%PDF-"))

    def test_clinical_document_can_be_generated_and_sent_to_print_queue(self):
        self.client.force_login(self.admin)
        patient = Patient.objects.create(full_name="Paciente Documento")
        appointment = Appointment.objects.create(
            patient=patient, starts_at=timezone.now(), reason="Control oftalmolÃ³gico"
        )
        response = self.client.post(reverse("clinical_documents", args=[appointment.pk]), {
            "document_type": ClinicalDocument.EXAMS,
            "exam_type": "OCT macular",
            "priority": "Normal",
            "indication": "Control de mÃ¡cula",
            "observations": "Comparar con estudio previo.",
            "action": "send",
            "target_floor": "3",
        })
        self.assertRedirects(
            response,
            f"{reverse('clinical_documents', args=[appointment.pk])}?type={ClinicalDocument.EXAMS}",
        )
        document = ClinicalDocument.objects.get(appointment=appointment)
        self.assertEqual(document.status, ClinicalDocument.SENT_TO_PRINT)
        with document.pdf.open("rb") as pdf:
            self.assertTrue(pdf.read().startswith(b"%PDF-"))
        job = PrintJob.objects.get()
        self.assertEqual(job.target_floor, 3)
        with job.document.open("rb") as pdf:
            self.assertTrue(pdf.read().startswith(b"%PDF-"))

    def test_medical_leave_allows_a_past_start_date(self):
        self.client.force_login(self.admin)
        patient = Patient.objects.create(full_name="Paciente Descanso")
        appointment = Appointment.objects.create(patient=patient, starts_at=timezone.now())
        past_start = timezone.localdate() - timedelta(days=4)
        response = self.client.post(reverse("clinical_documents", args=[appointment.pk]), {
            "document_type": ClinicalDocument.MEDICAL_LEAVE,
            "diagnosis": "Recuperación clínica",
            "leave_days": "3",
            "leave_start": past_start.isoformat(),
            "leave_end": (past_start + timedelta(days=2)).isoformat(),
            "instructions": "Reposo",
            "action": "generate",
        })
        self.assertRedirects(response, reverse("clinical_documents", args=[appointment.pk]) + "?type=medical_leave")
        document = ClinicalDocument.objects.get(appointment=appointment)
        self.assertEqual(document.payload["leave_start"], past_start.isoformat())

    def test_existing_document_send_returns_to_clinical_documents(self):
        self.client.force_login(self.admin)
        patient = Patient.objects.create(full_name="Paciente Impresión")
        appointment = Appointment.objects.create(patient=patient, starts_at=timezone.now())
        document = ClinicalDocument.objects.create(
            patient=patient, appointment=appointment, document_type=ClinicalDocument.MEDICAL_LEAVE,
            created_by=self.admin,
        )
        attach_pdf(document)
        response = self.client.post(reverse("clinical_document_send_to_print", args=[document.pk]), {
            "target_floor": "2",
        })
        self.assertRedirects(
            response,
            f"{reverse('clinical_documents', args=[appointment.pk])}?type={ClinicalDocument.MEDICAL_LEAVE}",
        )


class MedicalHistoryFlowTests(TestCase):
    def setUp(self):
        self.patient = Patient.objects.create(full_name="Paciente Alfa")
        self.other = Patient.objects.create(full_name="Paciente Beta")
        self.reception = get_user_model().objects.create_user("recepcion", password="StrongTestPass486!")
        self.clinician = get_user_model().objects.create_superuser("clinico", "clinico@example.test", "StrongTestPass486!")
        self.past = timezone.localtime(timezone.now() - timedelta(days=10)).replace(hour=10, minute=0, second=0, microsecond=0)
        self.appointment = Appointment.objects.create(patient=self.patient, starts_at=self.past, status=Appointment.ATTENDED)

    def _entry_data(self, **overrides):
        data = {
            "kind": "visit", "appointment": str(self.appointment.pk),
            "occurred_at_0": self.past.strftime("%Y-%m-%d"), "occurred_at_1": "10:00",
            "professional_name": "Dra. Ejemplo", "reason": "Control de prueba",
            "findings": "Hallazgo de prueba", "assessment": "Evaluación de prueba", "plan": "Plan de prueba",
        }
        data.update(overrides)
        return data

    def test_history_directory_displays_imported_appointment_date_only_for_imported_patients(self):
        self.appointment.imported_prior_appointments = 0
        self.appointment.imported_prior_missed = 0
        self.appointment.save(update_fields=['imported_prior_appointments', 'imported_prior_missed'])
        self.client.force_login(self.clinician)
        response = self.client.get(reverse('clinical_histories'))
        records = {patient.pk: patient for patient in response.context['patients']}
        self.assertEqual(timezone.localtime(records[self.patient.pk].imported_appointment_date).date(), self.past.date())
        self.assertIsNone(records[self.other.pk].imported_appointment_date)
        self.assertNotContains(response, 'Cita histórica')

    def test_clinical_pages_require_explicit_permissions_and_hide_links(self):
        urls = [reverse("clinical_histories"),
                reverse("patient_history", args=[self.patient.pk]),
                reverse("patient_history_edit", args=[self.patient.pk]),
                reverse("clinical_entry_new", args=[self.patient.pk]),
                reverse("clinical_entry_preview", args=[self.patient.pk])]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.reception)
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(self.client.post(url, {}).status_code, 403)
        self.assertNotContains(self.client.get(reverse("patients")), ">Historia clínica</a>")
        self.assertNotContains(self.client.get(reverse("appointments")), "Historia →")
        self.assertEqual(self.client.get(reverse("patient_edit", args=[self.patient.pk])).status_code, 200)

    def test_clinical_history_directory_searches_registered_patients(self):
        self.client.force_login(self.clinician)
        response = self.client.get(reverse("clinical_histories"), {"q": "Alfa"})
        self.assertContains(response, "Paciente Alfa")
        self.assertNotContains(response, "Paciente Beta")
        self.assertContains(response, reverse("patient_history", args=[self.patient.pk]))

    def test_background_and_multiple_visits_appear_in_patient_history(self):
        self.client.force_login(self.clinician)
        background = {"general_history": "Antecedente de prueba", "ocular_history": "Observación de prueba",
                      "family_history": "", "allergies": "Ninguna conocida", "medications": ""}
        response = self.client.post(reverse("patient_history_edit", args=[self.patient.pk]), background)
        self.assertRedirects(response, reverse("patient_history", args=[self.patient.pk]))
        self.assertEqual(self.patient.medical_history.updated_by, self.clinician)
        self.assertRedirects(self.client.post(reverse("clinical_entry_new", args=[self.patient.pk]), self._entry_data()),
                             reverse("patient_history", args=[self.patient.pk]))
        old_date = self.past - timedelta(days=100)
        second = self._entry_data(appointment="", occurred_at_0=old_date.strftime("%Y-%m-%d"),
                                  reason="Consulta anterior registrada después")
        self.assertRedirects(self.client.post(reverse("clinical_entry_new", args=[self.patient.pk]), second),
                             reverse("patient_history", args=[self.patient.pk]))
        self.assertEqual(self.patient.clinical_entries.count(), 2)
        self.assertTrue(all(entry.note_format == ClinicalEntry.MARKDOWN for entry in self.patient.clinical_entries.all()))
        page = self.client.get(reverse("patient_history", args=[self.patient.pk]))
        self.assertContains(page, "Antecedente de prueba")
        self.assertContains(page, "Control de prueba")
        self.assertContains(page, "Consulta anterior registrada después")
        self.assertContains(page, "Citas del paciente")
        self.assertEqual(page["Cache-Control"], "max-age=0, no-cache, no-store, must-revalidate, private")
        self.assertContains(self.client.get(reverse("patients")), ">Historia clínica</a>")

    def test_clinical_entry_rejects_other_patient_future_and_cancelled_appointments(self):
        self.client.force_login(self.clinician)
        other_appointment = Appointment.objects.create(patient=self.other, starts_at=self.past - timedelta(hours=1),
                                                       status=Appointment.ATTENDED)
        cancelled = Appointment.objects.create(patient=self.patient, starts_at=self.past - timedelta(hours=2),
                                               status=Appointment.CANCELLED)
        future = Appointment.objects.create(patient=self.patient, starts_at=timezone.now() + timedelta(days=2))
        url = reverse("clinical_entry_new", args=[self.patient.pk])
        for invalid in (other_appointment, cancelled, future):
            response = self.client.post(url, self._entry_data(appointment=str(invalid.pk)))
            self.assertEqual(response.status_code, 200)
            self.assertIn("appointment", response.context["form"].errors)
        tomorrow = timezone.localtime(timezone.now() + timedelta(days=1))
        response = self.client.post(url, self._entry_data(occurred_at_0=tomorrow.strftime("%Y-%m-%d"), appointment=""))
        self.assertIn("occurred_at", response.context["form"].errors)
        self.assertEqual(ClinicalEntry.objects.count(), 0)

    def test_appointment_with_clinical_entry_cannot_move_to_another_patient_or_be_marked_missed(self):
        self.client.force_login(self.clinician)
        self.client.post(reverse("clinical_entry_new", args=[self.patient.pk]), self._entry_data())
        url = reverse("appointment_edit", args=[self.appointment.pk])
        date_data = {"starts_at_0": self.past.strftime("%Y-%m-%d"), "starts_at_1": "10:00", "reason": ""}
        response = self.client.post(url, {**date_data, "patient": self.other.pk, "status": Appointment.ATTENDED})
        self.assertIn("patient", response.context["form"].errors)
        response = self.client.post(url, {**date_data, "patient": self.patient.pk, "status": Appointment.MISSED})
        self.assertIn("status", response.context["form"].errors)
        future = timezone.localtime(timezone.now() + timedelta(days=3))
        response = self.client.post(url, {**date_data, "starts_at_0": future.strftime("%Y-%m-%d"),
                                          "patient": self.patient.pk, "status": Appointment.ATTENDED})
        self.assertIn("starts_at", response.context["form"].errors)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.patient, self.patient)
        self.assertEqual(self.appointment.status, Appointment.ATTENDED)

    def test_clinical_text_is_escaped_and_entries_have_no_edit_route(self):
        self.client.force_login(self.clinician)
        self.client.post(reverse("clinical_entry_new", args=[self.patient.pk]),
                         self._entry_data(reason="<script>alert(1)</script>"))
        page = self.client.get(reverse("patient_history", args=[self.patient.pk]))
        self.assertNotContains(page, "<script>alert(1)</script>", html=False)
        self.assertContains(page, "&lt;script&gt;alert(1)&lt;/script&gt;", html=False)
        self.assertEqual(ClinicalEntry.objects.count(), 1)

    def test_markdown_preview_and_history_render_safe_formatting(self):
        self.client.force_login(self.clinician)
        note = "### Control\n\n**Hallazgo**\n\n- Primer punto\n\n<script>alert(1)</script>\n[enlace](javascript:alert(1))"
        preview_url = reverse("clinical_entry_preview", args=[self.patient.pk])
        self.assertEqual(self.client.get(preview_url).status_code, 405)
        preview = self.client.post(preview_url, {"reason": note})
        self.assertEqual(preview.status_code, 200)
        html = preview.json()["html"]
        self.assertIn("<h3>Control</h3>", html)
        self.assertIn("<strong>Hallazgo</strong>", html)
        self.assertIn("<li>Primer punto</li>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn('href="javascript:', html)
        self.assertIn("no-store", preview["Cache-Control"])
        self.assertEqual(self.client.post(preview_url, {"reason": "a" * 12001}).status_code, 400)
        self.client.post(reverse("clinical_entry_new", args=[self.patient.pk]), self._entry_data(reason=note))
        page = self.client.get(reverse("patient_history", args=[self.patient.pk]))
        self.assertContains(page, "<strong>Hallazgo</strong>", html=False)
        self.assertNotContains(page, "<script>alert(1)</script>", html=False)

    def test_older_plain_text_entries_keep_their_separate_details(self):
        ClinicalEntry.objects.create(patient=self.patient, appointment=self.appointment, occurred_at=self.past,
                                     reason="Motivo **literal**", findings="Hallazgo anterior", assessment="Evaluación anterior")
        self.client.force_login(self.clinician)
        page = self.client.get(reverse("patient_history", args=[self.patient.pk]))
        self.assertContains(page, "Motivo **literal**")
        self.assertContains(page, "Hallazgo anterior")
        self.assertNotContains(page, "<strong>literal</strong>", html=False)
        self.assertContains(self.client.get(reverse("clinical_entry_new", args=[self.patient.pk])), "data-clinical-editor")

    def test_markdown_preview_requires_csrf_token(self):
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.clinician)
        preview_url = reverse("clinical_entry_preview", args=[self.patient.pk])
        self.assertEqual(browser.post(preview_url, {"reason": "**Prueba**"}).status_code, 403)
        browser.get(reverse("clinical_entry_new", args=[self.patient.pk]))
        token = browser.cookies["csrftoken"].value
        response = browser.post(preview_url, {"reason": "**Prueba**"}, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 200)
        self.assertIn("<strong>Prueba</strong>", response.json()["html"])


class TechnicalDiagnosticsTests(TestCase):
    password = "TechAccess-Strong-486!"

    def setUp(self):
        self.superuser = get_user_model().objects.create_superuser(
            "system-admin", "admin@example.test", "Admin-Strong-486!",
        )
        self.technician = get_user_model().objects.create_user(
            "technician", password="User-Strong-486!",
        )
        permission = Permission.objects.get(codename="access_technical_dashboard")
        self.technician.user_permissions.add(permission)
        self.credential = TechnicalAccessCredential(updated_by=self.superuser)
        self.credential.set_password(self.password)
        self.credential.save()

    def test_anonymous_user_is_sent_to_the_real_login_route(self):
        response = self.client.get(reverse("technical_dashboard"))
        self.assertRedirects(response, reverse("login") + "?next=/soporte/")

    def unlock(self):
        self.client.force_login(self.technician)
        return self.client.post(reverse("technical_access"), {"password": self.password})

    def test_user_without_permission_cannot_open_or_unlock_technical_area(self):
        user = get_user_model().objects.create_user("reception-only", password="User-Strong-486!")
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("technical_access")).status_code, 403)
        self.assertEqual(self.client.get(reverse("technical_dashboard")).status_code, 403)
        self.assertNotContains(self.client.get(reverse("dashboard")), "Diagnóstico de WhatsApp")

    def test_superuser_sets_hashed_password_and_invalidates_previous_unlock(self):
        self.client.force_login(self.superuser)
        self.assertEqual(self.client.post(reverse("technical_access"), {"password": self.password}).status_code, 302)
        new_password = "New-Tech-Access-975!"
        response = self.client.post(reverse("technical_password"), {
            "password": new_password, "password_confirmation": new_password,
        })
        self.assertRedirects(response, reverse("technical_access"))
        self.credential.refresh_from_db()
        self.assertNotEqual(self.credential.password_hash, new_password)
        self.assertTrue(self.credential.check_password(new_password))
        self.assertRedirects(self.client.get(reverse("technical_dashboard")), reverse("technical_access") + "?next=/soporte/")

    @patch("clinic.views.webhook_status", return_value=True)
    @patch("clinic.views.connection", return_value="open")
    def test_technician_unlocks_dashboard_without_exposing_full_contact(self, connected, active):
        event = WhatsAppEventLog.objects.create(
            level=WhatsAppEventLog.ERROR,
            code=WhatsAppEventLog.REPLY_FAILED,
            summary="La respuesta no fue aceptada de forma verificable por Evolution API.",
            contact_hint="***4321",
            message_fingerprint="a" * 64,
        )
        self.assertRedirects(self.unlock(), reverse("technical_dashboard"))
        self.assertContains(self.client.get(reverse("dashboard")), "1 incidencia pendiente")
        response = self.client.get(reverse("technical_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "***4321")
        self.assertContains(response, "Evolution API")
        self.assertNotContains(response, "+51987654321")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("private", response["Cache-Control"])
        resolution = self.client.post(reverse("technical_event_resolve", args=[event.pk]), {"note": "Conexión revisada."})
        self.assertRedirects(resolution, reverse("technical_dashboard"))
        event.refresh_from_db()
        self.assertEqual(event.resolved_by, self.technician)
        self.assertIsNotNone(event.resolved_at)

    def test_five_wrong_passwords_temporarily_lock_the_browser_session(self):
        self.client.force_login(self.technician)
        for _ in range(5):
            response = self.client.post(reverse("technical_access"), {"password": "incorrect-password"})
        self.assertContains(response, "cinco minutos")
        response = self.client.post(reverse("technical_access"), {"password": self.password})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Demasiados intentos")

    def test_worker_removes_diagnostics_after_thirty_days(self):
        event = WhatsAppEventLog.objects.create(
            level=WhatsAppEventLog.WARNING,
            code=WhatsAppEventLog.UNSUPPORTED_CONTENT,
            summary="Contenido no compatible.",
        )
        WhatsAppEventLog.objects.filter(pk=event.pk).update(created_at=timezone.now() - timedelta(days=31))
        with patch.dict("os.environ", {"EVOLUTION_API_KEY": ""}):
            call_command("run_reminders", "--once")
        self.assertFalse(WhatsAppEventLog.objects.filter(pk=event.pk).exists())
