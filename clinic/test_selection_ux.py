from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import AppointmentForm, ClinicalEntryForm
from .models import ClinicalEntry, Diagnosis, Patient


class SelectionWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.doctor = get_user_model().objects.create_superuser('selection_demo')
        cls.patient = Patient.objects.create(full_name='Paciente de selección', dni='00009901', age=40)
        cls.other = Patient.objects.create(full_name='Paciente de selección', dni='00009902', age=45)

    def data(self, **changes):
        past = timezone.localtime(timezone.now() - timedelta(days=1))
        data = {'reason': 'Consulta ficticia', 'kind': 'visit', 'occurred_at_0': past.date().isoformat(),
                'occurred_at_1': '09:37', 'professional_name': 'Dr. Anibal Olivera',
                'medications-TOTAL_FORMS': '0', 'medications-INITIAL_FORMS': '0'}
        data.update(changes)
        return data

    def test_patient_options_distinguish_same_names_by_dni(self):
        field = AppointmentForm().fields['patient']
        self.assertIn(self.patient.dni, field.label_from_instance(self.patient))
        self.assertNotEqual(field.label_from_instance(self.patient), field.label_from_instance(self.other))
        self.assertEqual(field.clean(self.other.pk), self.other)
        with self.assertRaises(ValidationError):
            field.clean('Paciente de selección')

    def test_diagnosis_code_accepts_lowercase_and_preserves_free_description(self):
        form = ClinicalEntryForm(data=self.data(diagnosis_code='h99.8', diagnosis_name='Descripción ficticia de prueba'), patient=self.patient)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['diagnosis_code'], 'H99.8')
        self.assertEqual(form.cleaned_data['diagnosis_name'], 'Descripción ficticia de prueba')

    def test_known_code_rejects_conflicting_description(self):
        form = ClinicalEntryForm(data=self.data(diagnosis_code='H52.1', diagnosis_name='Descripción incompatible de prueba'), patient=self.patient)
        self.assertFalse(form.is_valid())
        self.assertIn('diagnosis_name', form.errors)

    def test_manual_code_requires_description(self):
        form = ClinicalEntryForm(data=self.data(diagnosis_code='H99.8'), patient=self.patient)
        self.assertFalse(form.is_valid())
        self.assertIn('diagnosis_name', form.errors)

    def test_known_code_uses_its_catalog_category(self):
        diagnosis = Diagnosis.objects.get(code='H52.1')
        form = ClinicalEntryForm(data=self.data(diagnosis_code=diagnosis.code, diagnosis_name=diagnosis.name, diagnosis_category='other'), patient=self.patient)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['diagnosis_category'], diagnosis.category)

    def test_selecting_diagnosis_does_not_prescribe_medications(self):
        self.client.force_login(self.doctor)
        diagnosis = Diagnosis.objects.get(code='H52.1')
        response = self.client.post(reverse('clinical_entry_new', args=[self.patient.pk]), self.data(diagnoses=[diagnosis.pk]))
        self.assertEqual(response.status_code, 302)
        entry = ClinicalEntry.objects.get(patient=self.patient)
        self.assertEqual(entry.diagnoses.get().code, diagnosis.code)
        self.assertFalse(entry.medications.exists())

    def test_appointment_keeps_exact_minutes(self):
        self.client.force_login(self.doctor)
        future = timezone.localdate() + timedelta(days=2)
        response = self.client.post(reverse('appointment_new'), {'patient': self.other.pk, 'starts_at_0': future.isoformat(), 'starts_at_1': '09:37', 'status': 'scheduled'})
        self.assertEqual(response.status_code, 302)
        appointment = self.other.appointments.get()
        self.assertEqual(timezone.localtime(appointment.starts_at).strftime('%H:%M'), '09:37')
