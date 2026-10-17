from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import AppointmentForm
from .models import Appointment, Patient


class AgendaExperienceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('agenda_ficticia')
        self.patient = Patient.objects.create(full_name='Paciente ficticio agenda', dni='00002001')
        self.client.force_login(self.user)
        predictor = patch('clinic.views.appointment_prediction', return_value=None)
        predictor.start()
        self.addCleanup(predictor.stop)
        self.start = timezone.localtime(timezone.now() + timedelta(days=3)).replace(hour=10, minute=0, second=0, microsecond=0)

    def data(self, start=None, **overrides):
        start = start or self.start
        result = {'patient': self.patient.pk, 'starts_at_0': start.date().isoformat(),
                  'starts_at_1': start.strftime('%H:%M'), 'status': Appointment.SCHEDULED,
                  'reason': 'Consulta de prueba'}
        result.update(overrides)
        return result

    def test_new_appointment_keeps_selected_day_without_inventing_time(self):
        response = self.client.get(reverse('appointment_new'), {'day': '2026-12-31', 'patient': self.patient.pk})
        self.assertEqual(response.context['form'].initial['starts_at'], [date(2026, 12, 31), None])
        self.assertEqual(response.context['form'].initial['patient'], self.patient)
        self.assertContains(response, 'value="2026-12-31"')

    def test_invalid_selected_days_do_not_prefill_or_crash(self):
        for value in ('invalid', '2026-02-30', '9999-01-01'):
            response = self.client.get(reverse('appointment_new'), {'day': value})
            self.assertEqual(response.status_code, 200)
            self.assertNotIn('starts_at', response.context['form'].initial)

    def test_specific_day_takes_priority_over_period(self):
        past = self.start - timedelta(days=60)
        appointment = Appointment.objects.create(patient=self.patient, starts_at=past)
        response = self.client.get(reverse('appointments'), {'day': past.date().isoformat(), 'period': 'upcoming'})
        self.assertEqual(list(response.context['appointments']), [appointment])
        self.assertEqual(response.context['period'], '')

    def test_future_attendance_and_absence_are_rejected(self):
        for status in (Appointment.ATTENDED, Appointment.MISSED):
            response = self.client.post(reverse('appointment_new'), self.data(status=status))
            self.assertEqual(response.status_code, 200)
            self.assertIn('status', response.context['form'].errors)
        self.assertFalse(Appointment.objects.exists())

    def test_past_absence_and_future_cancellation_are_allowed(self):
        for start, status in ((self.start - timedelta(days=10), Appointment.MISSED), (self.start, Appointment.CANCELLED)):
            response = self.client.post(reverse('appointment_new'), self.data(start, status=status))
            self.assertEqual(response.status_code, 302)
        self.assertEqual(Appointment.objects.count(), 2)

    def test_slot_taken_after_validation_shows_error_without_duplicate(self):
        original = AppointmentForm.is_valid

        def validate_then_reserve(form):
            valid = original(form)
            if valid:
                Appointment.objects.create(patient=self.patient, starts_at=self.start)
            return valid

        with patch.object(AppointmentForm, 'is_valid', validate_then_reserve):
            response = self.client.post(reverse('appointment_new'), self.data())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ese horario acaba de ocuparse')
        self.assertEqual(Appointment.objects.count(), 1)
        self.assertEqual(response.context['form']['reason'].value(), 'Consulta de prueba')

    def test_reschedule_resets_reminder_but_reason_edit_does_not(self):
        appointment = Appointment.objects.create(patient=self.patient, starts_at=self.start,
            reminder_attempts=1, reminder_sent_at=timezone.now(), reminder_message_id='fake-test-id')
        url = reverse('appointment_edit', args=[appointment.pk])
        self.assertEqual(self.client.post(url, self.data(reason='Otro motivo')).status_code, 302)
        appointment.refresh_from_db()
        self.assertEqual(appointment.reminder_attempts, 1)
        changed = self.start + timedelta(days=1)
        self.assertEqual(self.client.post(url, self.data(changed)).status_code, 302)
        appointment.refresh_from_db()
        self.assertEqual(appointment.starts_at, changed)
        self.assertEqual(appointment.reminder_attempts, 0)
        self.assertIsNone(appointment.reminder_sent_at)
        self.assertEqual(appointment.reminder_message_id, '')

    def test_edit_collision_preserves_previous_appointment(self):
        appointment = Appointment.objects.create(patient=self.patient, starts_at=self.start)
        occupied = self.start + timedelta(hours=1)
        Appointment.objects.create(patient=self.patient, starts_at=occupied)
        response = self.client.post(reverse('appointment_edit', args=[appointment.pk]), self.data(occupied))
        self.assertEqual(response.status_code, 200)
        appointment.refresh_from_db()
        self.assertEqual(appointment.starts_at, self.start)
