from django import forms
from datetime import timedelta
from django.utils import timezone
from .models import Appointment, ClinicalEntry, MedicalHistory, Patient

class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = ["full_name", "phone", "whatsapp_opt_in", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

class AppointmentForm(forms.ModelForm):
    starts_at = forms.SplitDateTimeField(
        label="Fecha y hora", widget=forms.SplitDateTimeWidget(date_attrs={"type": "date"}, time_attrs={"type": "time"}, date_format="%Y-%m-%d", time_format="%H:%M"),
    )

    class Meta:
        model = Appointment
        fields = ["patient", "starts_at", "reason", "status"]
        labels = {"patient": "Paciente"}

    def clean_starts_at(self):
        value = self.cleaned_data["starts_at"]
        if value.year < 2000 or value.year > 2100:
            raise forms.ValidationError("Seleccione una fecha válida.")
        return value

    def clean(self):
        cleaned = super().clean()
        starts_at = cleaned.get("starts_at")
        status = cleaned.get("status")
        if starts_at and status == Appointment.SCHEDULED:
            collision = Appointment.objects.filter(starts_at=starts_at, status=Appointment.SCHEDULED).exclude(pk=self.instance.pk)
            if collision.exists():
                self.add_error("starts_at", "Ya hay una cita programada a esa hora.")
        return cleaned


class MedicalHistoryForm(forms.ModelForm):
    class Meta:
        model = MedicalHistory
        fields = ["general_history", "ocular_history", "family_history", "allergies", "medications"]
        widgets = {field: forms.Textarea(attrs={"rows": 3}) for field in
                   ("general_history", "ocular_history", "family_history", "allergies", "medications")}


class ClinicalEntryForm(forms.ModelForm):
    occurred_at = forms.SplitDateTimeField(
        label="Fecha y hora de atención",
        widget=forms.SplitDateTimeWidget(date_attrs={"type": "date"}, time_attrs={"type": "time"},
                                         date_format="%Y-%m-%d", time_format="%H:%M"),
    )

    class Meta:
        model = ClinicalEntry
        fields = ["reason", "kind", "appointment", "occurred_at", "professional_name"]
        widgets = {"reason": forms.Textarea(attrs={"rows": 14, "placeholder": "Escribe aquí la atención completa. Puedes usar los botones para dar formato.", "spellcheck": "true"})}

    def __init__(self, *args, patient, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.patient = patient
        self.fields["appointment"].queryset = (Appointment.objects.filter(patient=patient, starts_at__lte=timezone.now())
                                                .exclude(status__in=[Appointment.CANCELLED, Appointment.MISSED])
                                                .order_by("-starts_at"))
        self.fields["appointment"].required = False
        self.fields["appointment"].empty_label = "Sin cita asociada"
        self.fields["reason"].help_text = "Una sola nota para motivo, evaluación, impresión e indicaciones. Usa los botones para títulos, negrita y listas."

    def clean_occurred_at(self):
        value = self.cleaned_data["occurred_at"]
        if value.year < 1900 or value > timezone.now() + timedelta(minutes=5):
            raise forms.ValidationError("Indica una fecha de atención válida que no sea futura.")
        return value

class UploadForm(forms.Form):
    file = forms.FileField(label="Archivo CSV, Excel o PDF")

    def clean_file(self):
        file = self.cleaned_data["file"]
        if file.size > 5 * 1024 * 1024:
            raise forms.ValidationError("El archivo no puede superar 5 MB.")
        if not file.name.lower().endswith((".csv", ".xlsx", ".pdf")):
            raise forms.ValidationError("Use un archivo .csv, .xlsx o .pdf.")
        return file
