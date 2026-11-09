from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from decimal import Decimal
import re
from datetime import date, timedelta
from django.utils import timezone
from .models import Appointment, ClinicalEntry, MedicalHistory, Patient, PrintJob, RevenueEntry, Diagnosis, DIAGNOSIS_CATEGORIES
from .clinical_forms import PROFESSIONAL_CHOICES, ProfessionalChoiceField

class PatientForm(forms.ModelForm):
    phone_country = forms.ChoiceField(
        label="Código", choices=[("+51", "+51 Perú"), ("other", "Otro país")], initial="+51"
    )

    class Meta:
        model = Patient
        fields = ["full_name", "dni", "birth_date", "age", "district", "registered_sex", "phone", "whatsapp_opt_in", "notes"]
        labels = {"district": "Procedencia / distrito", "age": "Edad registrada (si no conoces la fecha de nacimiento)"}
        widgets = {
            "dni": forms.TextInput(attrs={"inputmode": "numeric", "maxlength": "8", "placeholder": "8 dígitos"}),
            "birth_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "age": forms.NumberInput(attrs={"min": "0", "max": "120", "placeholder": "Ej. 42"}),
            "district": forms.TextInput(attrs={"placeholder": "Selecciona o escribe tu distrito", "list": "lima-districts", "autocomplete": "address-level2"}),
            "phone": forms.TextInput(attrs={"inputmode": "tel", "placeholder": "984 838 322"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["dni"].required = True
        self.fields["age"].required = False
        today = timezone.localdate()
        self.fields["birth_date"].widget.attrs.update({"min": f"{today.year - 120}-01-01", "max": today.isoformat()})
        self.fields["birth_date"].help_text = "La edad se calcula automáticamente. Si solo conoces la edad, completa el campo siguiente."
        if self.instance and self.instance.phone and not self.instance.phone.startswith("+51"):
            self.initial["phone_country"] = "other"
            self.initial["phone"] = self.instance.phone
        elif self.instance and self.instance.phone:
            self.initial["phone"] = self.instance.phone[3:]

    def clean_dni(self):
        dni = self.cleaned_data["dni"].strip()
        if not re.fullmatch(r"[0-9]{8}", dni):
            raise forms.ValidationError("Ingresa un DNI peruano de 8 dígitos.")
        if not (self.instance.pk and self.instance.dni == dni) and Patient.objects.filter(dni=dni).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ya existe un paciente con este DNI. Busca su ficha para registrar una nueva atención.")
        return dni

    def clean_birth_date(self):
        value = self.cleaned_data.get("birth_date")
        if value and (value > timezone.localdate() or value.year < timezone.localdate().year - 120):
            raise forms.ValidationError("Selecciona una fecha de nacimiento válida, hasta hoy y de los últimos 120 años.")
        return value

    def clean_age(self):
        age = self.cleaned_data["age"]
        if age is not None and not 0 <= age <= 120:
            raise forms.ValidationError("Ingresa una edad entre 0 y 120 años.")
        return age

    def clean(self):
        cleaned = super().clean()
        birth = cleaned.get("birth_date")
        if birth:
            today = timezone.localdate()
            cleaned["age"] = today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
        elif cleaned.get("age") is None and "birth_date" not in self.errors:
            self.add_error("birth_date", "Registra la fecha de nacimiento o la edad conocida.")
        return cleaned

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

class PatientChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, patient):
        return f"{patient.full_name} · DNI {patient.dni or 'sin registrar'}"


class AppointmentForm(forms.ModelForm):
    patient = PatientChoiceField(label="Paciente", queryset=Patient.objects.all(),
        widget=forms.Select(attrs={"data-patient-picker": ""}),
        help_text="Busca por nombre o DNI y selecciona la ficha correcta. Opciones de pacientes registrados.")
    starts_at = forms.SplitDateTimeField(
        label="Fecha y hora", widget=forms.SplitDateTimeWidget(date_attrs={"type": "date", "min": "2000-01-01", "max": "2100-12-31", "aria-label": "Fecha de la cita"}, time_attrs={"type": "time", "aria-label": "Hora de la cita"}, date_format="%Y-%m-%d", time_format="%H:%M"),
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
        self.fields["starts_at"].help_text = "Elige la fecha y abre el selector de hora, o escribe la hora exacta en formato de 24 horas. Hora de Lima."
        self.fields["status"].help_text = "Mantén Programada hasta la atención. Registra No asistió solo después de la hora de la cita."
        # The split widget must receive local time, not the UTC database value.
        if self.instance.pk and self.instance.starts_at:
            self.initial["starts_at"] = timezone.localtime(self.instance.starts_at)

    def clean_booking_channel(self):
        return self.cleaned_data.get("booking_channel") or Appointment.IN_PERSON

    def clean(self):
        cleaned = super().clean()
        starts_at = cleaned.get("starts_at")
        status = cleaned.get("status")
        if starts_at and starts_at > timezone.now() and status in (Appointment.ATTENDED, Appointment.MISSED):
            self.add_error("status", "Una cita futura no puede marcarse como asistida o no asistida.")
        return cleaned


class MedicalHistoryForm(forms.ModelForm):
    conditions = forms.MultipleChoiceField(label="Antecedentes conocidos", required=False,
        choices=[("diabetes_type_1", "Diabetes mellitus tipo 1"), ("diabetes_type_2", "Diabetes mellitus tipo 2"),
                 ("diabetes_gestational", "Diabetes mellitus gestacional"), ("hypertension", "Hipertensión arterial"),
                 ("tuberculosis", "Tuberculosis"), ("rheumatoid_arthritis", "Artritis reumatoide"),
                 ("coagulation_disorders", "Trastornos de la coagulación"), ("glaucoma", "Glaucoma"),
                 ("diabetes", "Diabetes (tipo no especificado, registro previo)"),
                 ("allergies", "Alergias"), ("drug_allergies", "RAMs / alergias medicamentosas"), ("other", "Otros")],
        widget=forms.CheckboxSelectMultiple)
    class Meta:
        model = MedicalHistory
        fields = ["conditions", "allergies", "drug_allergies", "other_history", "general_history", "ocular_history", "family_history", "medications"]
        widgets = {field: forms.Textarea(attrs={"rows": 3}) for field in
                   ("general_history", "ocular_history", "family_history", "allergies", "drug_allergies", "other_history", "medications")}

    def clean(self):
        cleaned = super().clean()
        conditions = cleaned.get("conditions", [])
        for option, field in [("allergies", "allergies"), ("drug_allergies", "drug_allergies"), ("other", "other_history")]:
            if option in conditions and not cleaned.get(field):
                self.add_error(field, "Describe el antecedente seleccionado.")
        return cleaned


class ClinicalEntryForm(forms.ModelForm):
    visit_mode = forms.ChoiceField(label="Registro", required=False, choices=[("full", "Consulta completa"), ("control", "Control / siguiente atención")], initial="full")

    diagnoses = forms.ModelMultipleChoiceField(label="Diagnósticos CIE-10", queryset=Diagnosis.objects.all(), required=False,
                                               widget=forms.CheckboxSelectMultiple())
    diagnosis_code = forms.RegexField(label="Código CIE-10 (sugerencias o ingreso manual)", regex=re.compile(r"^[A-Z][0-9]{2}(\.[0-9A-Z]{1,4})?$", re.IGNORECASE), max_length=12, required=False,
        widget=forms.TextInput(attrs={"list": "diagnosis-code-options", "placeholder": "Ej. H52.1", "autocomplete": "off"}),
        help_text="Opciones del catálogo local. Si falta el código, puedes escribirlo; verifica que corresponda al diagnóstico.",
        error_messages={"invalid": "Usa un código CIE-10, por ejemplo H52.1."})
    diagnosis_name = forms.CharField(label="Descripción del diagnóstico (texto libre)", max_length=240, required=False,
        widget=forms.TextInput(attrs={"placeholder": "Escribe la descripción correspondiente al código"}),
        help_text="Texto libre para un código nuevo. Si eliges uno del catálogo, se completa su descripción registrada.")
    diagnosis_category = forms.ChoiceField(label="Categoría (opciones predeterminadas)", choices=[("", "Seleccionar categoría")] + list(DIAGNOSIS_CATEGORIES), required=False)
    occurred_at = forms.SplitDateTimeField(
        label="Fecha y hora de atención",
        widget=forms.SplitDateTimeWidget(date_attrs={"type": "date", "aria-label": "Fecha de atención"}, time_attrs={"type": "time", "aria-label": "Hora de atención"},
                                         date_format="%Y-%m-%d", time_format="%H:%M"),
    )
    professional_name = ProfessionalChoiceField(label="Profesional tratante", choices=PROFESSIONAL_CHOICES,
                                                 required=True, initial=PROFESSIONAL_CHOICES[0][0])

    class Meta:
        model = ClinicalEntry
        fields = ["reason", "illness_duration", "symptoms", "observations", "biomicroscopy", "tonometry_right", "tonometry_left",
                  "ophthalmic_observations", "assessment", "plan", "kind", "appointment", "occurred_at", "professional_name"]
        labels = {"reason": "Motivo de consulta", "assessment": "Impresión diagnóstica adicional", "plan": "Tratamiento e indicaciones generales"}
        widgets = {field: forms.Textarea(attrs={"rows": 3}) for field in
                   ("reason", "symptoms", "observations", "biomicroscopy", "ophthalmic_observations", "assessment", "plan")}

    def __init__(self, *args, patient, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.patient = patient
        for name in ("biomicroscopy", "ophthalmic_observations"):
            self.fields[name].widget.attrs["rows"] = 2
        self.fields["occurred_at"].widget.widgets[0].attrs.update({
            "min": max(patient.birth_date or date(1900, 1, 1), date(1900, 1, 1)).isoformat(),
            "max": timezone.localtime(timezone.now() + timedelta(minutes=5)).date().isoformat(),
        })
        self.fields["appointment"].queryset = (Appointment.objects.filter(patient=patient, starts_at__lte=timezone.now())
                                                .exclude(status__in=[Appointment.CANCELLED, Appointment.MISSED])
                                                .order_by("-starts_at"))
        self.fields["appointment"].required = False
        self.fields["appointment"].empty_label = "Sin cita asociada"
        self.fields["reason"].help_text = "Describe por qué acude el paciente. También puedes dar formato al texto."
        self.is_control = (self.data.get("visit_mode") if self.is_bound else self.initial.get("visit_mode")) == "control"
        if self.is_control:
            self.fields["reason"].required = False
            self.fields["reason"].initial = "Control / siguiente atención"
            self.fields["observations"].label = "Medida / agudeza visual (OD y OI)"
            self.fields["observations"].help_text = "Registra la medida y su unidad o contexto; por ejemplo, agudeza visual o refracción por ojo."

        for field in ("tonometry_right", "tonometry_left"):
            self.fields[field].min_value = Decimal("0")
            self.fields[field].max_value = Decimal("100")
            self.fields[field].widget.attrs.update({"min": "0", "max": "100", "step": "0.01"})

    def clean(self):
        cleaned = super().clean()
        for field in ("tonometry_right", "tonometry_left"):
            value = cleaned.get(field)
            if value is not None and not Decimal("0") <= value <= Decimal("100"):
                self.add_error(field, "Registra un valor entre 0 y 100 mmHg.")
        if bool(cleaned.get("diagnosis_code")) != bool(cleaned.get("diagnosis_name")):
            self.add_error("diagnosis_name", "Completa el código CIE-10 y su descripción juntos.")
        if cleaned.get("diagnosis_code") and cleaned.get("diagnosis_name"):
            existing = Diagnosis.objects.filter(code=cleaned["diagnosis_code"]).first()
            if existing and cleaned["diagnosis_name"] != existing.name:
                self.add_error("diagnosis_name", f"El código {existing.code} ya está registrado como {existing.name}. Selecciónalo del catálogo o usa esa descripción.")
            elif existing:
                cleaned["diagnosis_category"] = existing.category
        return cleaned

    def clean_reason(self):
        return self.cleaned_data.get("reason") or ("Control / siguiente atención" if self.is_control else "")

    def clean_diagnosis_code(self):
        return self.cleaned_data.get("diagnosis_code", "").upper()

    def clean_occurred_at(self):
        value = self.cleaned_data["occurred_at"]
        if value.year < 1900 or value > timezone.now() + timedelta(minutes=5):
            raise forms.ValidationError("Indica una fecha de atención válida que no sea futura.")
        birth = self.instance.patient.birth_date
        if birth and timezone.localtime(value).date() < birth:
            raise forms.ValidationError("La atención no puede ser anterior al nacimiento del paciente.")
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
    patient = PatientChoiceField(label="Paciente", queryset=Patient.objects.all(), required=False,
        widget=forms.Select(attrs={"data-patient-picker": ""}))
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
    payment_method = forms.ChoiceField(label="Medio de pago", choices=RevenueEntry.PAYMENT_CHOICES,
        widget=forms.RadioSelect(attrs={"class": "payment-options"}))
    patient = PatientChoiceField(label="Paciente", queryset=Patient.objects.all(), required=False,
        widget=forms.Select(attrs={"data-patient-picker": ""}))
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
