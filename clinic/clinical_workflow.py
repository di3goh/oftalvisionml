"""Clinical snapshots and shared persistence for visits and documents."""
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from .models import Appointment, Diagnosis, EntryDiagnosis, EntryMedication, Medication, MedicalHistory
from .audit import log_activity


BACKGROUND_FIELDS = ("conditions", "general_history", "ocular_history", "family_history", "allergies", "drug_allergies", "other_history", "medications")


def background_for(patient):
    history = MedicalHistory.objects.filter(patient=patient).first()
    return {field: getattr(history, field) for field in BACKGROUND_FIELDS} if history else {}


def diagnosis_text(entry):
    if not entry:
        return ""
    diagnoses = "\n".join(f"{d.code} · {d.name}" for d in entry.diagnoses.all())
    return "\n".join(filter(None, [diagnoses, entry.assessment]))


def medication_rows(entry):
    if not entry:
        return []
    return [{field: getattr(item, field) for field in
             ("generic_name", "brand", "composition", "quantity", "presentation", "dose", "frequency", "duration", "route", "instructions")}
            for item in entry.medications.all()]


@transaction.atomic
def save_entry(form, medications, user):
    entry = form.save(commit=False)
    entry.note_format = entry.MARKDOWN
    entry.structured = True
    entry.created_by = user
    entry.background_snapshot = background_for(entry.patient)
    entry.save()
    for diagnosis in form.cleaned_data["diagnoses"]:
        EntryDiagnosis.objects.create(entry=entry, catalog=diagnosis, code=diagnosis.code, name=diagnosis.name, category=diagnosis.category)
    if form.cleaned_data.get("diagnosis_code"):
        code = form.cleaned_data["diagnosis_code"]
        name = form.cleaned_data["diagnosis_name"]
        category = form.cleaned_data.get("diagnosis_category") or "other"
        diagnosis, _ = Diagnosis.objects.get_or_create(code=code, defaults={"name": name, "category": category})
        if not entry.diagnoses.filter(code=code).exists():
            EntryDiagnosis.objects.create(entry=entry, catalog=diagnosis, code=code, name=name, category=category)
    for row in medications.rows:
        row = {key: value for key, value in row.items() if key != "DELETE"}
        catalog, _ = Medication.objects.get_or_create(**{field: row[field] for field in ("generic_name", "brand", "composition", "quantity", "presentation", "route")})
        EntryMedication.objects.create(entry=entry, catalog=catalog, **row)
    if entry.kind == entry.VISIT and entry.appointment_id:
        changed = Appointment.objects.filter(pk=entry.appointment_id, status=Appointment.SCHEDULED).update(status=Appointment.ATTENDED)
        if changed:
            log_activity(user, "updated", entry.appointment, "Cita marcada como atendida al registrar la atención.")
    return entry


def document_url(document):
    if document.entry_id:
        return reverse("clinical_entry_documents", args=[document.entry_id])
    return reverse("clinical_documents", args=[document.appointment_id])


def document_initial(entry, appointment, user):
    return {"professional_name": entry.professional_name if entry and entry.professional_name else "Dr. Anibal Olivera",
            "diagnosis": diagnosis_text(entry), "instructions": entry.plan if entry else "",
            "warnings": "\n".join(filter(None, [entry.background_snapshot.get("allergies"), entry.background_snapshot.get("drug_allergies")])) if entry else "",
            "consultation_summary": entry.reason if entry else appointment.reason if appointment else "",
            "leave_start": timezone.localtime(entry.occurred_at).date() if entry else timezone.localdate(),
            "priority": "Normal", "format": "full"}


def patient_snapshot(patient, day):
    return {"name": patient.full_name, "dni": patient.dni, "age": patient.age_on(day)}
