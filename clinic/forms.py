from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone
from .models import Appointment, ClinicalEntry, MedicalHistory, Patient, PrintJob, RevenueEntry

class PatientForm(forms.ModelForm):
    phone_country = forms.ChoiceField(
        label="Código", choices=[("+51", "+51 Perú"), ("other", "Otro país")], initial="+51"
    )

    class Meta:
        model = Patient
        fields = ["full_name", "dni", "age", "district", "registered_sex", "phone", "whatsapp_opt_in", "notes"]
        widgets = {
            "dni": forms.TextInput(attrs={"inputmode": "numeric", "maxlength": "8", "placeholder": "8 dígitos"}),
            "age": forms.NumberInput(attrs={"min": "0", "max": "120", "placeholder": "Ej. 42"}),
            "district": forms.TextInput(attrs={"placeholder": "Selecciona o escribe tu distrito", "list": "lima-districts", "autocomplete": "address-level2"}),
            "phone": forms.TextInput(attrs={"inputmode": "tel", "placeholder": "984 838 322"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["dni"].required = True
        self.fields["age"].required = True
        if self.instance and self.instance.phone and not self.instance.phone.startswith("+51"):
            self.initial["phone_country"] = "other"
            self.initial["phone"] = self.instance.phone
        elif self.instance and self.instance.phone:
            self.initial["phone"] = self.instance.phone[3:]

    def clean_dni(self):
        dni = self.cleaned_data["dni"].strip()
        if not dni.isdigit() or len(dni) != 8:
            raise forms.ValidationError("Ingresa un DNI peruano de 8 dígitos.")
        return dni

    def clean_age(self):
        age = self.cleaned_data["age"]
        if age is None or not 0 <= age <= 120:
            raise forms.ValidationError("Ingresa una edad entre 0 y 120 años.")
        return age

    def clean_phone(self):
        raw = "".join(char for char in self.cleaned_data["phone"] if char.isdigit() or char == "+")
        country = self.cleaned_data.get("phone_country", "+51")
        if not raw:
            return ""
        if country == "+51":
            if raw.startswith("51") and len(raw) == 11:
                raw = raw[2:]
            if len(raw) != 9 or not raw.isdigit() or raw[0] != "9":
                raise forms.ValidationError("Ingresa los 9 dígitos de un celular peruano, por ejemplo 984 838 322.")
            return "+51" + raw
        if not raw.startswith("+"):
            raise forms.ValidationError("Para otro país, escribe el número con código internacional, por ejemplo +34 600 000 000.")
        return raw

class AppointmentForm(forms.ModelForm):
    starts_at = forms.SplitDateTimeField(
        label="Fecha y hora", widget=forms.SplitDateTimeWidget(date_attrs={"type": "date"}, time_attrs={"type": "time"}, date_format="%Y-%m-%d", time_format="%H:%M"),
    )

    class Meta:
        model = Appointment
        fields = ["patient", "starts_at", "reason", "booking_channel", "status"]
        labels = {"patient": "Paciente"}

    def clean_starts_at(self):
        value = self.cleaned_data["starts_at"]
        if value.year < 2000 or value.year > 2100:
            raise forms.ValidationError("Seleccione una fecha válida.")
        return value

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["booking_channel"].required = False
        # The split widget must receive local time, not the UTC database value.
        if self.instance.pk and self.instance.starts_at:
            self.initial["starts_at"] = timezone.localtime(self.instance.starts_at)

    def clean_booking_channel(self):
        return self.cleaned_data.get("booking_channel") or Appointment.IN_PERSON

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


class PrintJobForm(forms.ModelForm):
    class Meta:
        model = PrintJob
        fields = ["title", "patient", "document", "target_floor", "note"]
        widgets = {"note": forms.TextInput(attrs={"placeholder": "Ej. Imprimir dos copias"})}

    def clean_document(self):
        document = self.cleaned_data["document"]
        if document.size > 10 * 1024 * 1024:
            raise forms.ValidationError("El PDF no puede superar 10 MB.")
        if not document.name.lower().endswith(".pdf"):
            raise forms.ValidationError("Solo se permiten documentos PDF.")
        header = document.read(5)
        document.seek(0)
        if header != b"%PDF-":
            raise forms.ValidationError("El archivo no contiene un PDF válido.")
        return document


class RevenueEntryForm(forms.ModelForm):
    class Meta:
        model = RevenueEntry
        fields = ["occurred_on", "patient", "concept", "amount", "payment_method", "reference", "notes"]
        widgets = {"occurred_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= Decimal("0"):
            raise forms.ValidationError("El importe debe ser mayor que cero.")
        return amount


class TechnicalUnlockForm(forms.Form):
    password = forms.CharField(
        label="Contraseña técnica",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password", "autofocus": True}),
    )


class TechnicalPasswordForm(forms.Form):
    password = forms.CharField(
        label="Nueva contraseña técnica",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    password_confirmation = forms.CharField(
        label="Repite la contraseña",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self):
        password = self.cleaned_data["password"]
        try:
            validate_password(password, user=self.user)
        except DjangoValidationError as exc:
            raise forms.ValidationError(exc.messages) from exc
        return password

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password") and cleaned.get("password_confirmation") != cleaned["password"]:
            self.add_error("password_confirmation", "Las contraseñas no coinciden.")
        return cleaned


class TechnicalResolutionForm(forms.Form):
    note = forms.CharField(
        label="Nota de resolución",
        required=False,
        max_length=200,
        widget=forms.TextInput(attrs={"placeholder": "Ej. Se reconectó el teléfono; no incluyas datos del paciente."}),
    )
