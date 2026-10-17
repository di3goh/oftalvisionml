from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .clinical_forms import ClinicalDocumentForm, PROFESSIONAL_CHOICES
from .forms import ClinicalEntryForm
from .models import ClinicalDocument, ClinicalEntry, Patient

class ProfessionalChoiceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser('professional_test', 'professional@example.test', 'StrongProfessional486!')
        self.patient = Patient.objects.create(full_name='Paciente profesional', dni='00004001')
        self.client.force_login(self.user)

    def test_attention_and_document_forms_show_both_current_professionals(self):
        entry_form = ClinicalEntryForm(patient=self.patient)
        document_form = ClinicalDocumentForm(document_type=ClinicalDocument.CONSULTATION)
        self.assertEqual(entry_form.fields['professional_name'].choices, PROFESSIONAL_CHOICES)
        self.assertEqual(document_form.fields['professional_name'].choices, PROFESSIONAL_CHOICES)

    def test_both_professionals_are_valid_attention_values(self):
        for name, _ in PROFESSIONAL_CHOICES:
            form = ClinicalEntryForm({'reason': 'Control', 'kind': ClinicalEntry.VISIT,
                'occurred_at_0': (timezone.localdate() - timedelta(days=1)).isoformat(),
                'occurred_at_1': '10:00', 'professional_name': name}, patient=self.patient)
            self.assertTrue(form.is_valid(), form.errors)

    def test_document_page_exposes_the_two_professionals(self):
        appointment = self.patient.appointments.create(starts_at=timezone.now() - timedelta(hours=1))
        response = self.client.get(reverse('clinical_documents', args=[appointment.pk]))
        self.assertContains(response, 'Dr. Anibal Olivera')
        self.assertContains(response, 'Dra. Rayzza Yesenia Oliveros Chavez')
