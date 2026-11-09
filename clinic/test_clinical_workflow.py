from datetime import date, timedelta
from io import BytesIO
import json
import tempfile
from unittest.mock import patch
from PIL import Image
import pdfplumber
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.urls import reverse
from django.utils import timezone
from .clinical_forms import AnnotationForm, ClinicalDocumentForm
from .clinical_documents import build_pdf, medication_identity
from .forms import PatientForm, MedicalHistoryForm
from .models import (Patient, Appointment, MedicalHistory, ClinicalEntry, ClinicalDocument,
                     Diagnosis, EntryDiagnosis, Medication, EntryMedication, ClinicalService, ClinicalImage, ImageAnnotation)


class StructuredClinicalWorkflowTests(TestCase):
    def test_prescription_separates_strength_without_changing_dose_or_compounds(self):
        item = {"composition": "PARACETAMOL 500 MG", "presentation": "TABLETA", "dose": "2 tabletas"}
        name, strength = medication_identity(item)
        self.assertEqual(name, "PARACETAMOL\nTABLETA")
        self.assertEqual(strength, "500 MG")
        self.assertEqual(item["dose"], "2 tabletas")
        self.assertEqual(medication_identity({"composition": "COMPONENTE 0.4 %", "presentation": "GOTA"}), ("COMPONENTE\nGOTA", "0.4 %"))
        compound = "TOBRAMICINA 0.3% + DEXAMETASONA 0.1%"
        self.assertEqual(medication_identity({"composition": compound}), (compound, ""))

    def setUp(self):
        self.storage = tempfile.TemporaryDirectory()
        self.override = override_settings(MEDIA_ROOT=self.storage.name)
        self.override.enable()
        self.addCleanup(self.storage.cleanup)
        self.addCleanup(self.override.disable)
        self.doctor = get_user_model().objects.create_superuser("doctor_ficticio", "doctor@example.test", "SyntheticTest486!")
        self.reception = get_user_model().objects.create_user("recepcion_ficticia")
        self.patient = Patient.objects.create(full_name="Paciente Ficticio de Prueba", dni="00001001", birth_date=date(1980, 5, 12), phone="+51900000001", district="Procedencia de prueba")
        self.past = timezone.localtime(timezone.now() - timedelta(days=30)).replace(hour=10, minute=0, second=0, microsecond=0)
        self.client.force_login(self.doctor)

    def entry_data(self, **extra):
        data = {"reason": "Motivo de prueba", "kind": "visit", "occurred_at_0": self.past.date().isoformat(), "occurred_at_1": "10:00",
                "professional_name": "Profesional ficticio", "illness_duration": "Tres días", "symptoms": "Síntoma de prueba",
                "observations": "Observación de prueba", "biomicroscopy": "Evaluación de prueba", "tonometry_right": "14.25", "tonometry_left": "15.00",
                "ophthalmic_observations": "Observación ocular", "plan": "Tratamiento de prueba", "diagnoses": [Diagnosis.objects.get(code="H52.1").pk],
                "medications-TOTAL_FORMS": "1", "medications-INITIAL_FORMS": "0", "medications-0-generic_name": "Medicamento ficticio",
                "medications-0-brand": "Marca ficticia", "medications-0-presentation": "Descripción conservada",
                "medications-0-dose": "Dosis de prueba", "medications-0-frequency": "Frecuencia de prueba", "medications-0-duration": "Duración de prueba",
                "medications-0-instructions": "Indicación de prueba", "medications-0-route": "Oftálmica"}
        data.update(extra)
        return data

    def create_entry(self, **extra):
        response = self.client.post(reverse("clinical_entry_new", args=[self.patient.pk]), self.entry_data(**extra))
        self.assertEqual(response.status_code, 302)
        return ClinicalEntry.objects.order_by("-pk").first()

    def image_upload(self):
        image = BytesIO()
        Image.new("RGB", (100, 80), "white").save(image, "PNG")
        return SimpleUploadedFile("ojo_ficticio.png", image.getvalue(), content_type="image/png")

    def test_visit_marks_associated_scheduled_appointment_attended(self):
        appointment = Appointment.objects.create(patient=self.patient, starts_at=self.past)
        entry = self.create_entry(appointment=str(appointment.pk))
        appointment.refresh_from_db()
        self.assertEqual(entry.appointment_id, appointment.pk)
        self.assertEqual(appointment.status, Appointment.ATTENDED)
        from .models import ActivityLog
        self.assertTrue(ActivityLog.objects.filter(summary="Cita marcada como atendida al registrar la atención.").exists())

    def test_addendum_does_not_mark_scheduled_appointment_attended(self):
        appointment = Appointment.objects.create(patient=self.patient, starts_at=self.past)
        self.create_entry(appointment=str(appointment.pk), kind="addendum")
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.SCHEDULED)

    def test_invalid_visit_does_not_change_appointment_status(self):
        appointment = Appointment.objects.create(patient=self.patient, starts_at=self.past)
        response = self.client.post(reverse("clinical_entry_new", args=[self.patient.pk]),
                                    self.entry_data(appointment=str(appointment.pk), reason=""))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(ClinicalEntry.objects.exists())
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.SCHEDULED)

    def test_agenda_day_filter_orders_by_hour_and_searches_dni(self):
        later = Appointment.objects.create(patient=self.patient, starts_at=self.past + timedelta(hours=3))
        earlier = Appointment.objects.create(patient=self.patient, starts_at=self.past)
        Appointment.objects.create(patient=self.patient, starts_at=self.past + timedelta(days=1))
        response = self.client.get(reverse("appointments"), {"day": self.past.date().isoformat(), "q": self.patient.dni})
        self.assertEqual(list(response.context["appointments"]), [earlier, later])
        self.assertEqual(response.context["result_count"], 2)
        self.assertContains(response, "Iniciar atención")
        self.client.force_login(self.reception)
        response = self.client.get(reverse("appointments"), {"day": self.past.date().isoformat()})
        self.assertNotContains(response, "Iniciar atención")
        self.assertNotContains(response, "Historia clínica</a>")

    def test_dashboard_period_filters_match_their_metrics(self):
        now = timezone.now()
        upcoming = Appointment.objects.create(patient=self.patient, starts_at=now + timedelta(days=1))
        Appointment.objects.create(patient=self.patient, starts_at=now + timedelta(days=8))
        missed = Appointment.objects.create(patient=self.patient, starts_at=now, status=Appointment.MISSED)
        Appointment.objects.create(patient=self.patient, starts_at=now - timedelta(days=40), status=Appointment.MISSED)
        response = self.client.get(reverse("appointments"), {"period": "upcoming", "status": "scheduled"})
        self.assertEqual(list(response.context["appointments"]), [upcoming])
        response = self.client.get(reverse("appointments"), {"period": "month", "status": "missed"})
        self.assertEqual(list(response.context["appointments"]), [missed])

    def test_invalid_agenda_day_falls_back_to_all_dates(self):
        Appointment.objects.create(patient=self.patient, starts_at=self.past)
        response = self.client.get(reverse("appointments"), {"day": "fecha-invalida"})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context["day"])
        self.assertEqual(response.context["result_count"], 1)

    def test_dashboard_counts_all_day_appointments_beyond_preview(self):
        Appointment.objects.bulk_create([Appointment(patient=self.patient, starts_at=self.past + timedelta(minutes=i)) for i in range(12)])
        response = self.client.get(reverse("dashboard"), {"day": self.past.date().isoformat()})
        self.assertEqual(response.context["day_count"], 12)
        self.assertEqual(len(response.context["day_appointments"]), 10)
        self.assertContains(response, reverse("appointments") + "?day=" + self.past.date().isoformat())

    def test_correction_prefills_treatment_and_restricts_patient(self):
        entry = self.create_entry()
        page = self.client.get(reverse("clinical_entry_new", args=[self.patient.pk]), {"source": entry.pk})
        self.assertContains(page, "Registrar aclaración")
        self.assertContains(page, "Medicamento ficticio")
        self.assertEqual(page.context["form"].initial["kind"], "addendum")
        other = Patient.objects.create(full_name="Otro paciente ficticio")
        response = self.client.get(reverse("clinical_entry_new", args=[other.pk]), {"source": entry.pk})
        self.assertEqual(response.status_code, 404)

    def test_brand_only_prescription_and_composition_search(self):
        entry = self.create_entry(**{"medications-0-generic_name": "", "medications-0-composition": "Composición ficticia"})
        self.assertEqual(entry.medications.get().generic_name, "")
        response = self.client.get(reverse("clinical_catalog"), {"q": "Composición ficticia"})
        self.assertEqual(len(response.json()["medications"]), 1)
        response = self.client.post(reverse("clinical_entry_documents", args=[entry.pk]), {
            "document_type": "medications", "action": "draft"})
        self.assertRedirects(response, reverse("clinical_entry_documents", args=[entry.pk]) + "?type=medications")
        self.assertEqual(ClinicalDocument.objects.get(entry=entry).payload["medications"][0]["generic_name"], "")

    def test_birth_date_calculates_age_and_preserves_unknown_birth_legacy_age(self):
        self.assertEqual(self.patient.age_on(date(2020, 5, 11)), 39)
        self.assertEqual(self.patient.age_on(date(2020, 5, 12)), 40)
        legacy = Patient(full_name="Anterior", age=55)
        self.assertEqual(legacy.current_age, 55)
        form = PatientForm({"full_name": "Paciente Nuevo Ficticio", "dni": "00001002", "birth_date": "1980-05-12", "age": "1", "phone_country": "+51"})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().current_age, self.patient.current_age)
        invalid = PatientForm({"full_name": "Futuro", "dni": "00001003", "birth_date": (timezone.localdate() + timedelta(days=1)).isoformat(), "phone_country": "+51"})
        self.assertFalse(invalid.is_valid())
        self.assertIn("birth_date", invalid.errors)

    def test_duplicate_dni_is_rejected_and_search_finds_existing_patient(self):
        response = self.client.post(reverse("patient_new"), {"full_name": "Duplicado Ficticio", "dni": self.patient.dni, "age": "30", "phone_country": "+51"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("dni", response.context["form"].errors)
        self.assertEqual(Patient.objects.filter(dni=self.patient.dni).count(), 1)
        self.assertContains(self.client.get(reverse("clinical_histories"), {"q": self.patient.dni}), self.patient.full_name)

    def test_new_patient_can_continue_to_an_appointment_with_patient_preselected(self):
        response = self.client.post(reverse("patient_new"), {"full_name": "Otro Paciente Ficticio", "dni": "00001004", "birth_date": "1990-01-01", "phone_country": "+51", "next_action": "appointment"})
        patient = Patient.objects.get(dni="00001004")
        self.assertRedirects(response, f"{reverse('appointment_new')}?patient={patient.pk}")
        self.assertEqual(self.client.get(response.url).context["form"].initial["patient"], patient)

    def test_prescription_can_print_non_pharmacological_treatment(self):
        entry = self.create_entry(**{"medications-TOTAL_FORMS": "0"})
        response = self.client.post(reverse("clinical_entry_documents", args=[entry.pk]), {"document_type": "medications", "action": "generate"})
        self.assertEqual(response.status_code, 302)
        document = ClinicalDocument.objects.get()
        self.assertEqual(document.payload["medications"], [])
        self.assertIn(entry.plan, self.pdf_text(document))

    def test_background_selections_require_details(self):
        form = MedicalHistoryForm({"conditions": ["allergies", "drug_allergies", "other"]})
        self.assertFalse(form.is_valid())
        self.assertEqual(set(form.errors), {"allergies", "drug_allergies", "other_history"})
        form = MedicalHistoryForm({"conditions": ["diabetes", "allergies"], "allergies": "Alergia de prueba"})
        self.assertTrue(form.is_valid(), form.errors)

    def test_clinic_background_options_and_rams_and_other_details(self):
        options = dict(MedicalHistoryForm().fields["conditions"].choices)
        for key in ("diabetes_type_1", "diabetes_type_2", "diabetes_gestational", "hypertension", "tuberculosis", "rheumatoid_arthritis", "coagulation_disorders"):
            self.assertIn(key, options)
        form = MedicalHistoryForm({"conditions": ["drug_allergies", "other"], "drug_allergies": "RAM de prueba", "other_history": "Antecedente de prueba"})
        self.assertTrue(form.is_valid(), form.errors)

    def test_service_catalog_separates_clinic_and_referral_and_pdf_keeps_scope(self):
        clinic = ClinicalService.objects.get(name="Gonioscopia")
        referral = ClinicalService.objects.get(name="Facoemulsificación")
        form = ClinicalDocumentForm({"services": [str(clinic.pk), str(referral.pk)], "indication": "Indicación de prueba", "priority": "Normal"}, document_type="exams")
        self.assertTrue(form.is_valid(), form.errors)
        payload = form.payload()
        self.assertEqual([item["scope"] for item in payload["selected_services"]], ["clinic", "referral"])
        patient = Patient.objects.create(full_name="Paciente catálogo")
        document = ClinicalDocument.objects.create(patient=patient, document_type="exams", payload={**payload, "services": payload["selected_services"]})
        content = self.pdf_text(document)
        self.assertIn("Exámenes disponibles en la clínica", content)
        self.assertIn("Solicitar o derivar", content)
        self.assertIn("disponibilidad por confirmar", content)

    def test_exams_screen_renders_both_order_groups(self):
        appointment = Appointment.objects.create(patient=self.patient, starts_at=self.past)
        response = self.client.get(reverse("clinical_documents", args=[appointment.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Exámenes disponibles en la clínica")
        self.assertContains(response, "Solicitar o derivar")
        self.assertContains(response, "Gonioscopia")
        self.assertContains(response, "Facoemulsificación")

    def test_medication_details_are_snapshotted_into_visit(self):
        entry = self.create_entry(**{"medications-0-composition": "Composición de prueba", "medications-0-quantity": "Cantidad de prueba"})
        item = entry.medications.get()
        self.assertEqual(item.composition, "Composición de prueba")
        self.assertEqual(item.quantity, "Cantidad de prueba")
        self.assertEqual(item.catalog.composition, item.composition)

    def test_two_visits_keep_separate_diagnoses_treatments_and_background_snapshots(self):
        history = MedicalHistory.objects.create(patient=self.patient, conditions=["diabetes"], allergies="Alergia antigua")
        first = self.create_entry()
        history.allergies = "Alergia nueva"
        history.save()
        page = self.client.get(reverse("clinical_entry_new", args=[self.patient.pk]))
        self.assertContains(page, "Consulta anterior")
        self.assertContains(page, "Observación de prueba")
        self.assertContains(page, "H52.1")
        self.assertContains(page, "Medicamento ficticio")
        second = self.create_entry(reason="Segunda consulta", plan="Tratamiento nuevo")
        first.refresh_from_db()
        self.assertEqual(first.reason, "Motivo de prueba")
        self.assertEqual(first.plan, "Tratamiento de prueba")
        self.assertEqual(first.background_snapshot["allergies"], "Alergia antigua")
        self.assertEqual(second.background_snapshot["allergies"], "Alergia nueva")
        diagnosis = Diagnosis.objects.get(code="H52.1")
        diagnosis.name = "Nombre del catálogo modificado"
        diagnosis.save()
        self.assertEqual(first.diagnoses.get().name, "Miopía")
        self.assertEqual(Medication.objects.count(), 1)
        self.assertEqual(EntryMedication.objects.count(), 2)

    def test_control_saves_without_reason_and_keeps_history(self):
        url = reverse("clinical_entry_new", args=[self.patient.pk])
        response = self.client.get(url + "?mode=control")
        self.assertTrue(response.context["form"].is_control)
        response = self.client.post(url, self.entry_data(visit_mode="control", reason="", illness_duration="", symptoms="", observations="OD 20/20; OI 20/25", tonometry_right="", tonometry_left=""))
        self.assertEqual(response.status_code, 302)
        entry = ClinicalEntry.objects.get()
        self.assertTrue(entry.reason.startswith("Control"))
        self.assertEqual(entry.observations, "OD 20/20; OI 20/25")
        self.assertIsNone(entry.tonometry_right)

    def test_control_references_last_diagnosis_without_copying_it(self):
        previous = ClinicalEntry.objects.create(patient=self.patient, reason="Consulta", occurred_at=self.past)
        EntryDiagnosis.objects.create(entry=previous, code="H52.1", name="Miopía", category="refraction")
        ClinicalEntry.objects.create(patient=self.patient, reason="Control", occurred_at=self.past + timedelta(days=1))
        url = reverse("clinical_entry_new", args=[self.patient.pk])
        response = self.client.get(url + "?mode=control")
        self.assertEqual(response.context["previous_diagnosis_entry"], previous)
        self.assertContains(response, "H52.1")
        self.assertContains(response, "Añadir o actualizar diagnóstico")
        response = self.client.post(url, self.entry_data(visit_mode="control", reason="", diagnoses=[]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(EntryDiagnosis.objects.count(), 1)

    def test_medication_instructions_are_optional(self):
        response = self.client.post(reverse("clinical_entry_new", args=[self.patient.pk]),
            self.entry_data(**{"medications-0-dose": "", "medications-0-frequency": "", "medications-0-duration": ""}))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ClinicalEntry.objects.count(), 1)
        self.assertEqual(EntryMedication.objects.get().dose, "")

    def test_invalid_tonometry_cannot_partially_save_visit(self):
        response = self.client.post(reverse("clinical_entry_new", args=[self.patient.pk]), self.entry_data(tonometry_right="-1"))
        self.assertIn("tonometry_right", response.context["form"].errors)
        self.assertEqual(ClinicalEntry.objects.count(), 0)
        self.assertEqual(EntryDiagnosis.objects.count(), 0)

    def test_save_and_continue_uses_same_entry_for_images_and_documents(self):
        response = self.client.post(reverse("clinical_entry_new", args=[self.patient.pk]), self.entry_data(next_action="documents"))
        entry = ClinicalEntry.objects.get()
        self.assertRedirects(response, reverse("clinical_entry_documents", args=[entry.pk]))
        self.assertIsNone(entry.appointment)
        self.assertEqual(self.client.get(reverse("clinical_entry_images", args=[entry.pk])).status_code, 200)

    def test_prescription_uses_saved_treatment_date_and_ignores_forged_medications(self):
        entry = self.create_entry()
        response = self.client.post(reverse("clinical_entry_documents", args=[entry.pk]), {
            "document_type": "medications", "action": "generate", "medication": "Medicamento manipulado", "diagnosis": "Diagnóstico manipulado", "instructions": "Texto manipulado"})
        self.assertEqual(response.status_code, 302)
        document = ClinicalDocument.objects.get(entry=entry)
        self.assertEqual(document.issued_on, self.past.date())
        self.assertEqual(document.payload["medications"][0]["generic_name"], "Medicamento ficticio")
        self.assertEqual(document.payload["instructions"], entry.plan)
        self.assertIn("H52.1", document.payload["diagnosis"])
        self.patient.full_name = "Nombre cambiado después"
        self.patient.save()
        text = self.pdf_text(document)
        self.assertIn("Paciente Ficticio de Prueba", text)
        self.assertNotIn("Nombre cambiado después", text)
        self.assertIn(self.patient.dni, text)
        self.assertIn(self.past.strftime("%d/%m/%Y"), text)
        self.assertNotIn(self.patient.phone, text)
        self.assertNotIn("Medicamento manipulado", text)

    def pdf_text(self, document):
        with pdfplumber.open(BytesIO(build_pdf(document))) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)

    def test_optical_values_and_both_eye_specs_are_saved_and_formatted(self):
        entry = self.create_entry()
        data = {"document_type": "optical", "action": "generate", "right_sphere": "+1.24", "left_sphere": "-2.50", "right_cylinder": "-0.50",
                "right_add": "1.25", "right_axis": "10", "left_axis": "180", "right_pupillary_distance": "3.10", "left_pupillary_distance": "3.20",
                "right_lens_type": "Monofocal", "left_lens_type": "Progresivo", "right_treatments": ["Antirreflejo", "Filtro UV"],
                "left_treatments": ["Fotocromático"], "right_material": "Material de prueba"}
        response = self.client.post(reverse("clinical_entry_documents", args=[entry.pk]), data)
        self.assertEqual(response.status_code, 302)
        document = ClinicalDocument.objects.get(entry=entry)
        self.assertEqual(document.payload["right_sphere"], "+1.24")
        self.assertEqual(document.payload["right_add"], "+1.25")
        self.assertEqual(len(document.payload["right_treatments"]), 2)
        text = self.pdf_text(document)
        for value in ["+1.24", "-2.50", "+1.25", "180°", "3.10 cm", "Filtro UV", "Antirreflejo"]:
            self.assertIn(value, text)

    def test_invalid_optical_values_are_rejected_without_creating_document(self):
        entry = self.create_entry()
        for field, value in [("right_sphere", "1.245"), ("right_axis", "181"), ("right_axis", "-10"), ("right_pupillary_distance", "-1"), ("right_sphere", "NaN")]:
            response = self.client.post(reverse("clinical_entry_documents", args=[entry.pk]), {"document_type": "optical", "action": "generate", "left_sphere": "1.25", field: value})
            self.assertEqual(response.status_code, 200)
            self.assertIn(field, response.context["form"].errors)
        self.assertEqual(ClinicalDocument.objects.count(), 0)

    def test_draft_can_be_resumed_and_updated_once_then_becomes_immutable(self):
        entry = self.create_entry()
        url = reverse("clinical_entry_documents", args=[entry.pk])
        data = {"document_type": "consultation", "format": "full", "consultation_summary": "Motivo inicial", "instructions": "Sugerencias iniciales", "action": "draft"}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        draft = ClinicalDocument.objects.get()
        self.assertContains(self.client.get(url, {"draft": draft.pk}), "Motivo inicial")
        self.assertEqual(self.client.post(url, {**data, "draft_id": draft.pk, "consultation_summary": "Motivo actualizado", "action": "generate"}).status_code, 302)
        self.assertEqual(ClinicalDocument.objects.count(), 1)
        draft.refresh_from_db()
        self.assertEqual(draft.payload["consultation_summary"], "Motivo actualizado")
        self.assertEqual(self.client.post(url, {**data, "draft_id": draft.pk}).status_code, 404)

    def test_both_constancia_formats_use_same_stored_visit(self):
        entry = self.create_entry()
        url = reverse("clinical_entry_documents", args=[entry.pk])
        for format_name in ("full", "brief"):
            self.assertEqual(self.client.post(url, {"document_type": "consultation", "format": format_name,
                "consultation_summary": entry.reason, "diagnosis": "H52.1 · Miopía", "instructions": "Sugerencias de prueba", "action": "generate"}).status_code, 302)
        full, brief = list(ClinicalDocument.objects.order_by("pk"))
        self.assertIn(entry.reason, self.pdf_text(full))
        self.assertIn("Sugerencias de prueba", self.pdf_text(full))
        self.assertIn("H52.1", self.pdf_text(brief))
        self.assertNotIn("Sugerencias de prueba", self.pdf_text(brief))

    def test_invalid_action_and_foreign_draft_do_not_save_data(self):
        entry = self.create_entry()
        url = reverse("clinical_entry_documents", args=[entry.pk])
        self.assertEqual(self.client.post(url, {"document_type": "exams", "action": "invalid"}).status_code, 400)
        self.assertEqual(ClinicalDocument.objects.count(), 0)
        other = ClinicalEntry.objects.create(patient=self.patient, reason="Otra atención", occurred_at=self.past)
        draft = ClinicalDocument.objects.create(patient=self.patient, entry=other, document_type="exams")
        self.assertEqual(self.client.get(url, {"draft": draft.pk}).status_code, 400)

    def test_legacy_optical_draft_and_documents_remain_available_after_recording_visit(self):
        appointment = Appointment.objects.create(patient=self.patient, starts_at=self.past, status=Appointment.ATTENDED)
        draft = ClinicalDocument.objects.create(patient=self.patient, appointment=appointment, document_type="optical",
            payload={"right_sphere": "1.24", "right_axis": "10°", "pupillary_distance": "64", "treatment": "Tratamiento anterior", "material": "Material anterior"})
        entry = self.create_entry(appointment=str(appointment.pk))
        page = self.client.get(reverse("clinical_entry_documents", args=[entry.pk]))
        self.assertContains(page, "Retomar borrador previo")
        url = reverse("clinical_documents", args=[appointment.pk])
        self.assertContains(self.client.get(url, {"draft": draft.pk}), "Material anterior")
        response = self.client.post(url, {"draft_id": draft.pk, "document_type": "optical", "action": "generate", "right_sphere": "1.24", "right_axis": "10"})
        self.assertEqual(response.status_code, 302)
        draft.refresh_from_db()
        self.assertEqual(draft.payload["legacy_optical"]["pupillary_distance"], "64")
        text = self.pdf_text(draft)
        self.assertIn("unidad no registrada", text)
        self.assertNotIn("64 cm", text)

    def test_draft_type_is_not_changed_by_a_forged_request(self):
        entry = self.create_entry()
        draft = ClinicalDocument.objects.create(patient=self.patient, entry=entry, document_type="consultation",
            payload={"format": "full", "consultation_summary": "Motivo anterior"})
        response = self.client.post(reverse("clinical_entry_documents", args=[entry.pk]), {
            "draft_id": draft.pk, "document_type": "exams", "action": "draft", "format": "full", "consultation_summary": "Motivo corregido"})
        self.assertEqual(response.status_code, 302)
        draft.refresh_from_db()
        self.assertEqual(draft.document_type, "consultation")
        self.assertEqual(draft.payload["consultation_summary"], "Motivo corregido")

    def test_visit_cannot_precede_the_patients_birth_date(self):
        response = self.client.post(reverse("clinical_entry_new", args=[self.patient.pk]), self.entry_data(occurred_at_0="1979-01-01"))
        self.assertIn("occurred_at", response.context["form"].errors)
        self.assertEqual(ClinicalEntry.objects.count(), 0)

    def test_original_image_is_private_and_annotations_are_versioned_with_conflict_detection(self):
        entry = self.create_entry()
        upload = self.image_upload()
        original_bytes = upload.read()
        upload.seek(0)
        response = self.client.post(reverse("clinical_entry_images", args=[entry.pk]), {"original": upload, "eye": "OD", "caption": "Imagen ficticia"})
        self.assertEqual(response.status_code, 302)
        image = ClinicalImage.objects.get()
        url = reverse("clinical_image_annotate", args=[image.pk])
        shapes = [{"type": "rect", "points": [[0.1, 0.2], [0.4, 0.5]], "color": "#ef4444", "text": ""}]
        self.assertRedirects(self.client.post(url, {"shapes": json.dumps(shapes), "note": "Observación inicial", "revision": "0"}), url)
        self.assertEqual(self.client.post(url, {"shapes": "[]", "note": "Cambio en conflicto", "revision": "0"}).status_code, 200)
        self.assertEqual(ImageAnnotation.objects.count(), 1)
        self.assertRedirects(self.client.post(url, {"shapes": "[]", "note": "Nueva versión", "revision": "1"}), url)
        self.assertEqual(ImageAnnotation.objects.count(), 2)
        self.assertEqual(image.annotations.get(revision=1).shapes, shapes)
        with image.original.open("rb") as saved:
            self.assertEqual(saved.read(), original_bytes)
        response = self.client.get(reverse("clinical_image_original", args=[image.pk]))
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(b"".join(response.streaming_content), original_bytes)
        self.assertContains(self.client.get(url, {"revision": "1"}), "Observación inicial")

    def test_invalid_image_and_annotation_payloads_are_rejected(self):
        entry = self.create_entry()
        for name, content in [("mal.png", b"not an image"), ("mal.svg", b"<svg><script/></svg>")]:
            response = self.client.post(reverse("clinical_entry_images", args=[entry.pk]), {"original": SimpleUploadedFile(name, content), "eye": "OD"})
            self.assertIn("original", response.context["form"].errors)
        self.assertEqual(ClinicalImage.objects.count(), 0)
        for shapes in ["{}", '[{"type":"script","points":[[0,0]]}]', '[{"type":"pen","points":[[NaN,0]]}]', '[{"type":"pen","points":[[-1,0]]}]']:
            form = AnnotationForm({"shapes": shapes, "revision": "0"})
            self.assertFalse(form.is_valid())

    def test_permissions_and_csrf_protect_every_new_write_and_private_endpoint(self):
        entry = self.create_entry()
        image = ClinicalImage.objects.create(entry=entry, original=self.image_upload(), eye="OI")
        urls = [reverse("clinical_entry_documents", args=[entry.pk]), reverse("clinical_entry_images", args=[entry.pk]),
                reverse("clinical_image_original", args=[image.pk]), reverse("clinical_image_annotate", args=[image.pk]), reverse("clinical_catalog")]
        self.client.force_login(self.reception)
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 403)
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.doctor)
        for url in urls[:2] + [urls[3]]:
            self.assertEqual(browser.post(url, {}).status_code, 403)

    def test_catalog_suggestions_are_scoped_to_the_typed_generic_or_brand(self):
        self.create_entry()
        response = self.client.get(reverse("clinical_catalog"), {"q": "Medicamento ficticio"})
        self.assertEqual(response.json()["medications"][0]["presentation"], "Descripción conservada")
        self.assertEqual(self.client.get(reverse("clinical_catalog"), {"q": "Sin coincidencia"}).json()["medications"], [])

    def test_long_prescription_has_multiple_pages_without_losing_text(self):
        document = ClinicalDocument(patient=self.patient, issued_on=self.past.date(), document_number="DOC-PRUEBA", document_type="medications",
            payload={"diagnosis": "H52.1 · Miopía", "medications": [{"medication": "Medicamento ficticio " + str(i), "presentation": "Presentación " * 20,
                "dose": "Dosis de prueba", "frequency": "Frecuencia de prueba", "duration": "Duración de prueba", "instructions": "Observación " * 20} for i in range(12)],
                "instructions": "Texto final de prueba"}, created_by=self.doctor)
        with pdfplumber.open(BytesIO(build_pdf(document))) as pdf:
            self.assertGreater(len(pdf.pages), 1)
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
            self.assertIn("Medicamento ficticio 11", text)
            self.assertIn("Texto final de prueba", text)


class LegacyClinicalMigrationTests(TransactionTestCase):
    def test_migration_preserves_existing_notes_patient_age_and_medication_descriptions(self):
        executor = MigrationExecutor(connection)
        before = [("clinic", "0011_bookingconversation_remote_jid")]
        after = [("clinic", "0013_initial_diagnosis_catalog")]
        executor.migrate(before)
        try:
            apps = executor.loader.project_state(before).apps
            OldPatient = apps.get_model("clinic", "Patient")
            patient = OldPatient.objects.create(full_name="Paciente Migración Ficticia", age=44, dni="00002001")
            old_entry = apps.get_model("clinic", "ClinicalEntry").objects.create(patient=patient, reason="Nota Markdown **anterior**",
                note_format="markdown", occurred_at=timezone.now() - timedelta(days=3), findings="Hallazgo anterior", plan="Plan anterior")
            appointment = apps.get_model("clinic", "Appointment").objects.create(patient=patient, starts_at=timezone.now() - timedelta(days=3))
            old_document = apps.get_model("clinic", "ClinicalDocument").objects.create(patient=patient, appointment=appointment, document_type="medications",
                payload={"medications": [{"medication": "Medicamento Migración Ficticio", "presentation": "Descripción original conservada"}]})
            executor = MigrationExecutor(connection)
            executor.migrate(after)
            self.assertEqual(Patient.objects.get(pk=patient.pk).age, 44)
            self.assertIsNone(Patient.objects.get(pk=patient.pk).birth_date)
            entry = ClinicalEntry.objects.get(pk=old_entry.pk)
            self.assertEqual(entry.reason, "Nota Markdown **anterior**")
            self.assertEqual(entry.findings, "Hallazgo anterior")
            self.assertFalse(entry.structured)
            document = ClinicalDocument.objects.get(pk=old_document.pk)
            self.assertIsNone(document.entry)
            self.assertEqual(document.payload["medications"][0]["presentation"], "Descripción original conservada")
            self.assertTrue(Medication.objects.filter(generic_name="Medicamento Migración Ficticio", presentation="Descripción original conservada").exists())
        finally:
            MigrationExecutor(connection).migrate(after)
