from django.conf import settings
from datetime import timedelta
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator
from django.db import models
from django.utils import timezone
from uuid import uuid4
from unicodedata import normalize

phone_validator = RegexValidator(r"^\+[1-9]\d{7,14}$", "Use formato internacional, por ejemplo +51987654321.")

class Patient(models.Model):
    MALE = "masculino"
    FEMALE = "femenino"
    SEX_CHOICES = [(MALE, "Masculino"), (FEMALE, "Femenino")]
    full_name = models.CharField("nombre completo", max_length=160)
    dni = models.CharField("DNI", max_length=8, blank=True, validators=[RegexValidator(r"^[0-9]{8}$", "Ingresa un DNI peruano de 8 dígitos.")])
    age = models.PositiveSmallIntegerField("edad", null=True, blank=True)
    birth_date = models.DateField("fecha de nacimiento", null=True, blank=True)
    district = models.CharField("distrito", max_length=100, blank=True)
    registered_sex = models.CharField("sexo registrado", max_length=10, choices=SEX_CHOICES, blank=True)
    phone = models.CharField("WhatsApp", max_length=16, blank=True, validators=[phone_validator])
    whatsapp_opt_in = models.BooleanField("aceptó recordatorios por WhatsApp", default=False)
    notes = models.TextField("notas administrativas", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name

    def clean(self):
        super().clean()
        errors = {}
        unchanged_dni = self.pk and Patient.objects.filter(pk=self.pk, dni=self.dni).exists()
        if self.dni and not unchanged_dni and Patient.objects.filter(dni=self.dni).exclude(pk=self.pk).exists():
            errors["dni"] = "Ya existe un paciente con este DNI. Utiliza su ficha para registrar otra atención."
        today = timezone.localdate()
        if self.birth_date and (self.birth_date > today or self.birth_date.year < today.year - 120):
            errors["birth_date"] = "Registra una fecha de nacimiento válida."
        if self.age is not None and not 0 <= self.age <= 120:
            errors["age"] = "Registra una edad entre 0 y 120 años."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.birth_date:
            self.age = self.age_on()
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"age"}
        return super().save(*args, **kwargs)

    def age_on(self, day=None):
        day = day or timezone.localdate()
        if self.birth_date:
            return day.year - self.birth_date.year - ((day.month, day.day) < (self.birth_date.month, self.birth_date.day))
        return self.age

    @property
    def current_age(self):
        return self.age_on()

class Appointment(models.Model):
    SCHEDULED = "scheduled"
    ATTENDED = "attended"
    MISSED = "missed"
    CANCELLED = "cancelled"
    IN_PERSON = "presencial"
    WHATSAPP = "whatsapp"
    CHANNEL_CHOICES = [(IN_PERSON, "Presencial"), (WHATSAPP, "WhatsApp")]
    STATUS_CHOICES = [(SCHEDULED, "Programada"), (ATTENDED, "Asistió"), (MISSED, "No asistió"), (CANCELLED, "Cancelada")]
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name="appointments")
    starts_at = models.DateTimeField("fecha y hora")
    booked_at = models.DateTimeField("fecha de reserva", default=timezone.now)
    status = models.CharField("estado", max_length=12, choices=STATUS_CHOICES, default=SCHEDULED)
    reason = models.CharField("motivo breve", max_length=160, blank=True)
    booking_channel = models.CharField("canal de reserva", max_length=12, choices=CHANNEL_CHOICES, default=IN_PERSON)
    risk_probability = models.FloatField(null=True, blank=True)
    risk_level = models.CharField("nivel de riesgo", max_length=6, blank=True)
    risk_source = models.CharField(max_length=20, blank=True)
    imported_prior_appointments = models.PositiveIntegerField(null=True, blank=True)
    imported_prior_missed = models.PositiveIntegerField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    reminder_message_id = models.CharField(max_length=150, blank=True)
    reminder_error = models.CharField(max_length=250, blank=True)
    reminder_attempts = models.PositiveSmallIntegerField(default=0)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["starts_at"]
        indexes = [models.Index(fields=["status", "starts_at"], name="clinic_appo_status_2d3472_idx")]

    def __str__(self):
        return f"{self.patient} · {self.starts_at:%Y-%m-%d %H:%M}"

    def clean(self):
        if not self.pk or not ClinicalEntry.objects.filter(appointment_id=self.pk).exists():
            return
        previous = Appointment.objects.get(pk=self.pk)
        errors = {}
        if self.patient_id and self.patient_id != previous.patient_id:
            errors["patient"] = "Esta cita ya tiene registros clínicos y no puede cambiar de paciente."
        if self.status in (self.CANCELLED, self.MISSED):
            errors["status"] = "Esta cita ya tiene registros clínicos; no puede marcarse como cancelada o no asistida."
        if self.starts_at and self.starts_at > timezone.now() + timedelta(minutes=5):
            errors["starts_at"] = "Una cita con atención registrada no puede moverse al futuro."
        if errors:
            raise ValidationError(errors)

    @property
    def risk_percent(self):
        return round(self.risk_probability * 100) if self.risk_probability is not None else None

    @property
    def reminder_display(self):
        from .reminders import reminder_display
        return reminder_display(self)

class BookingConversation(models.Model):
    remote_jid = models.CharField(max_length=80, unique=True)
    phone = models.CharField(max_length=16, null=True, blank=True, db_index=True, validators=[phone_validator])
    step = models.CharField(max_length=20, default="idle")
    full_name = models.CharField(max_length=160, blank=True)
    appointment_reason = models.CharField(max_length=160, blank=True)
    requested_date = models.DateField(null=True, blank=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    reminder_consent = models.BooleanField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

class InboundWhatsAppMessage(models.Model):
    message_id = models.CharField(max_length=150, unique=True)
    conversation = models.ForeignKey(BookingConversation, on_delete=models.CASCADE)
    reply_attempted_at = models.DateTimeField(null=True, blank=True)
    reply_accepted_at = models.DateTimeField(null=True, blank=True)
    reply_error = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class WhatsAppEventLog(models.Model):
    SUCCESS = "success"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    LEVEL_CHOICES = [
        (SUCCESS, "Correcto"), (INFO, "Informativo"),
        (WARNING, "Advertencia"), (ERROR, "Error"),
    ]

    REPLY_ACCEPTED = "reply_accepted"
    REPLY_FAILED = "reply_failed"
    DUPLICATE = "duplicate"
    IGNORED_EVENT = "ignored_event"
    WRONG_INSTANCE = "wrong_instance"
    MALFORMED_PAYLOAD = "malformed_payload"
    IGNORED_GROUP = "ignored_group"
    IGNORED_BROADCAST = "ignored_broadcast"
    CONTACT_UNRESOLVED = "contact_unresolved"
    UNSUPPORTED_CONTENT = "unsupported_content"
    PROCESSING_ERROR = "processing_error"
    CODE_CHOICES = [
        (REPLY_ACCEPTED, "Respuesta aceptada por Evolution"),
        (REPLY_FAILED, "Evolution rechazó o no confirmó la respuesta"),
        (DUPLICATE, "Evento duplicado"),
        (IGNORED_EVENT, "Evento no procesable"),
        (WRONG_INSTANCE, "Instancia distinta"),
        (MALFORMED_PAYLOAD, "Evento incompleto o inválido"),
        (IGNORED_GROUP, "Mensaje de grupo ignorado"),
        (IGNORED_BROADCAST, "Difusión o estado ignorado"),
        (CONTACT_UNRESOLVED, "Contacto no resoluble"),
        (UNSUPPORTED_CONTENT, "Contenido no compatible"),
        (PROCESSING_ERROR, "Error interno del bot"),
    ]

    level = models.CharField(max_length=10, choices=LEVEL_CHOICES)
    code = models.CharField(max_length=32, choices=CODE_CHOICES)
    summary = models.CharField(max_length=220)
    contact_hint = models.CharField(max_length=12, blank=True)
    message_fingerprint = models.CharField(max_length=64, blank=True)
    error_type = models.CharField(max_length=80, blank=True)
    inbound_message = models.ForeignKey(InboundWhatsAppMessage, null=True, blank=True,
                                        on_delete=models.SET_NULL, related_name="diagnostic_events")
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="resolved_whatsapp_events")
    resolution_note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        default_permissions = ()
        permissions = [("access_technical_dashboard", "Puede acceder al diagnóstico técnico")]
        indexes = [
            models.Index(fields=["level", "created_at"], name="clinic_wa_level_created_idx"),
            models.Index(fields=["code", "created_at"], name="clinic_wa_code_created_idx"),
        ]
        verbose_name = "evento técnico de WhatsApp"
        verbose_name_plural = "eventos técnicos de WhatsApp"


class TechnicalAccessCredential(models.Model):
    key = models.CharField(max_length=40, unique=True, default="whatsapp-diagnostics", editable=False)
    password_hash = models.CharField(max_length=128)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                   related_name="updated_technical_credentials")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        default_permissions = ()
        verbose_name = "credencial de acceso técnico"
        verbose_name_plural = "credenciales de acceso técnico"

    def set_password(self, raw_password):
        from django.contrib.auth.hashers import make_password
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password):
        from django.contrib.auth.hashers import check_password
        return check_password(raw_password, self.password_hash)

    @classmethod
    def current(cls):
        return cls.objects.filter(key="whatsapp-diagnostics").first()


class MedicalHistory(models.Model):
    patient = models.OneToOneField(Patient, on_delete=models.PROTECT, related_name="medical_history")
    general_history = models.TextField("antecedentes personales", blank=True, max_length=3000)
    ocular_history = models.TextField("antecedentes oculares", blank=True, max_length=3000)
    family_history = models.TextField("antecedentes familiares", blank=True, max_length=3000)
    allergies = models.TextField("alergias", blank=True, max_length=2000)
    medications = models.TextField("medicación actual", blank=True, max_length=2000)
    conditions = models.JSONField(default=list, blank=True)
    drug_allergies = models.TextField("RAMs (reacciones adversas a medicamentos)", blank=True, max_length=2000)
    other_history = models.TextField("otros antecedentes", blank=True, max_length=2000)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                   related_name="updated_medical_histories")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "historia clínica"
        verbose_name_plural = "historias clínicas"
        default_permissions = ("add", "change", "view")


class ClinicalEntry(models.Model):
    VISIT = "visit"
    ADDENDUM = "addendum"
    PLAIN = "plain"
    MARKDOWN = "markdown"
    KIND_CHOICES = [(VISIT, "Atención"), (ADDENDUM, "Aclaración")]
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name="clinical_entries")
    appointment = models.ForeignKey(Appointment, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="clinical_entries", verbose_name="cita asociada")
    occurred_at = models.DateTimeField("fecha y hora de atención")
    kind = models.CharField("tipo de registro", max_length=12, choices=KIND_CHOICES, default=VISIT)
    professional_name = models.CharField("profesional tratante", max_length=160, blank=True)
    reason = models.TextField("nota clínica", max_length=12000)
    note_format = models.CharField(max_length=8, choices=[(PLAIN, "Texto"), (MARKDOWN, "Markdown")], default=PLAIN)
    findings = models.TextField("evaluación y hallazgos", blank=True, max_length=3000)
    assessment = models.TextField("impresión clínica", blank=True, max_length=3000)
    plan = models.TextField("plan e indicaciones", blank=True, max_length=3000)
    structured = models.BooleanField(default=False)
    illness_duration = models.CharField("tiempo de enfermedad", max_length=160, blank=True)
    symptoms = models.TextField("signos y síntomas", max_length=3000, blank=True)
    observations = models.TextField("observaciones", max_length=3000, blank=True)
    biomicroscopy = models.TextField("biomicroscopia", max_length=3000, blank=True)
    tonometry_right = models.DecimalField("tonometría OD (mmHg)", max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(100)])
    tonometry_left = models.DecimalField("tonometría OI (mmHg)", max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(100)])
    ophthalmic_observations = models.TextField("observaciones oftalmológicas", max_length=3000, blank=True)
    background_snapshot = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                   related_name="created_clinical_entries")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_at", "-pk"]
        verbose_name = "entrada clínica"
        verbose_name_plural = "entradas clínicas"
        default_permissions = ("add", "view")
        constraints = [
            models.CheckConstraint(condition=models.Q(tonometry_right__isnull=True) | models.Q(tonometry_right__gte=0, tonometry_right__lte=100), name="valid_right_tonometry"),
            models.CheckConstraint(condition=models.Q(tonometry_left__isnull=True) | models.Q(tonometry_left__gte=0, tonometry_left__lte=100), name="valid_left_tonometry"),
        ]

    def clean(self):
        errors = {}
        if self.occurred_at and self.occurred_at > timezone.now() + timedelta(minutes=5):
            errors["occurred_at"] = "La atención no puede tener una fecha futura."
        if self.appointment_id:
            if self.patient_id and self.appointment.patient_id != self.patient_id:
                errors["appointment"] = "La cita debe pertenecer a este paciente."
            elif self.appointment.status in (Appointment.CANCELLED, Appointment.MISSED):
                errors["appointment"] = "No se puede asociar una atención a una cita cancelada o no asistida."
            elif self.appointment.starts_at > timezone.now() + timedelta(minutes=5):
                errors["appointment"] = "La cita aún no ha ocurrido."
        if errors:
            raise ValidationError(errors)


def print_job_upload_to(instance, filename):
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else "pdf"
    return f"print_queue/{timezone.localdate():%Y/%m}/{uuid4().hex}.{extension}"


def clinical_document_upload_to(instance, filename):
    return f"clinical_documents/{timezone.localdate():%Y/%m}/{uuid4().hex}.pdf"


class PrintJob(models.Model):
    FLOOR_CHOICES = [(1, "Primer piso"), (2, "Segundo piso"), (3, "Tercer piso")]
    PENDING = "pending"
    PRINTING = "printing"
    PRINTED = "printed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    IN_PERSON = "presencial"
    WHATSAPP = "whatsapp"
    CHANNEL_CHOICES = [(IN_PERSON, "Presencial"), (WHATSAPP, "WhatsApp")]
    STATUS_CHOICES = [
        (PENDING, "Pendiente"), (PRINTING, "En proceso"), (PRINTED, "Impreso"),
        (FAILED, "Con error"), (CANCELLED, "Cancelado"),
    ]
    title = models.CharField("nombre del documento", max_length=160)
    patient = models.ForeignKey(Patient, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="print_jobs", verbose_name="paciente")
    document = models.FileField("archivo PDF", upload_to=print_job_upload_to)
    original_filename = models.CharField(max_length=180)
    target_floor = models.PositiveSmallIntegerField("piso de destino", choices=FLOOR_CHOICES)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=PENDING)
    note = models.CharField("instrucción breve", max_length=200, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                   related_name="created_print_jobs")
    claimed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="claimed_print_jobs")
    printed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="printed_print_jobs")
    claimed_at = models.DateTimeField(null=True, blank=True)
    printed_at = models.DateTimeField(null=True, blank=True)
    reprint_count = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [("process_printjob", "Puede procesar la cola de impresión")]


class ClinicalDocument(models.Model):
    EXAMS = "exams"
    MEDICATIONS = "medications"
    OPTICAL = "optical"
    CONSULTATION = "consultation"
    MEDICAL_LEAVE = "medical_leave"
    OPTICAL_SALE = "optical_sale"
    DRAFT = "draft"
    GENERATED = "generated"
    SENT_TO_PRINT = "sent_to_print"
    TYPE_CHOICES = [
        (EXAMS, "Receta de exámenes"), (MEDICATIONS, "Receta de medicamentos"),
        (OPTICAL, "Receta óptica"), (CONSULTATION, "Constancia de cita médica"),
        (MEDICAL_LEAVE, "Descanso médico"), (OPTICAL_SALE, "Orden óptica"),
    ]
    STATUS_CHOICES = [(DRAFT, "Borrador"), (GENERATED, "PDF generado"),
                      (SENT_TO_PRINT, "Enviado a impresiones")]
    appointment = models.ForeignKey(Appointment, null=True, blank=True, on_delete=models.PROTECT, related_name="clinical_documents")
    entry = models.ForeignKey(ClinicalEntry, null=True, blank=True, on_delete=models.PROTECT, related_name="documents")
    issued_on = models.DateField("fecha de atención", null=True, blank=True)
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name="clinical_documents")
    document_type = models.CharField(max_length=16, choices=TYPE_CHOICES)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=DRAFT)
    document_number = models.CharField(max_length=24, unique=True, blank=True)
    payload = models.JSONField(default=dict)
    pdf = models.FileField(upload_to=clinical_document_upload_to, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                   related_name="created_clinical_documents")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [("generate_clinicaldocument", "Puede generar documentos clínicos")]

    def save(self, *args, **kwargs):
        if not self.document_number:
            self.document_number = f"DOC-{uuid4().hex[:16].upper()}"
        super().save(*args, **kwargs)

    @property
    def clinical_date(self):
        if self.issued_on:
            return self.issued_on
        if self.entry_id:
            return timezone.localtime(self.entry.occurred_at).date()
        if self.appointment_id:
            return timezone.localtime(self.appointment.starts_at).date()
        return timezone.localtime(self.created_at).date() if self.created_at else timezone.localdate()

    @property
    def download_filename(self):
        """Readable download name; storage itself remains private and random."""
        name = normalize("NFKD", self.patient.full_name).encode("ascii", "ignore").decode()
        name = "_".join("".join(char for char in word if char.isalnum()) for word in name.split()) or "Paciente"
        labels = {self.EXAMS: "RecetaExamenes", self.MEDICATIONS: "RecetaMedica", self.OPTICAL: "RecetaOptica", self.CONSULTATION: "ConstanciaCita", self.MEDICAL_LEAVE: "DescansoMedico", self.OPTICAL_SALE: "OrdenOptica"}
        generated_on = self.clinical_date
        return f"{name}_{labels[self.document_type]}_{generated_on:%d%m%Y}.pdf"


DIAGNOSIS_CATEGORIES = [
    ("cataract", "Catarata"), ("refraction", "Trastornos de refracción"),
    ("other", "Otros trastornos oftalmológicos"),
]


class Diagnosis(models.Model):
    code = models.CharField("CIE-10", max_length=12, unique=True)
    name = models.CharField("diagnóstico", max_length=240)
    category = models.CharField("categoría", max_length=20, choices=DIAGNOSIS_CATEGORIES)

    class Meta:
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.code} · {self.name}"


class EntryDiagnosis(models.Model):
    entry = models.ForeignKey(ClinicalEntry, on_delete=models.PROTECT, related_name="diagnoses")
    catalog = models.ForeignKey(Diagnosis, null=True, on_delete=models.SET_NULL)
    code = models.CharField(max_length=12)
    name = models.CharField(max_length=240)
    category = models.CharField(max_length=20, choices=DIAGNOSIS_CATEGORIES)

    class Meta:
        ordering = ["pk"]


class Medication(models.Model):
    generic_name = models.CharField("nombre genérico", max_length=160, blank=True)
    category = models.CharField("categoría del documento fuente", max_length=160, blank=True)
    brand = models.CharField("marca comercial", max_length=160, blank=True)
    composition = models.CharField("composición", max_length=500, blank=True)
    quantity = models.CharField("cantidad", max_length=120, blank=True)
    presentation = models.CharField("presentación / descripción", max_length=240, blank=True)
    route = models.CharField("vía de administración", max_length=80, blank=True)

    class Meta:
        ordering = ["generic_name", "brand"]
        constraints = [models.UniqueConstraint(fields=["generic_name", "brand", "composition", "quantity", "presentation", "route"], name="unique_medication_catalog_item")]


class EntryMedication(models.Model):
    entry = models.ForeignKey(ClinicalEntry, on_delete=models.PROTECT, related_name="medications")
    catalog = models.ForeignKey(Medication, null=True, on_delete=models.SET_NULL)
    generic_name = models.CharField("nombre genérico", max_length=160, blank=True)
    brand = models.CharField("marca comercial", max_length=160, blank=True)
    composition = models.CharField("composición", max_length=500, blank=True)
    quantity = models.CharField("cantidad", max_length=120, blank=True)
    presentation = models.CharField("presentación / descripción", max_length=240, blank=True)
    dose = models.CharField("dosis", max_length=160)
    frequency = models.CharField("frecuencia", max_length=160)
    duration = models.CharField("duración", max_length=160)
    route = models.CharField("vía", max_length=80, blank=True)
    instructions = models.CharField("indicaciones", max_length=1000, blank=True)

    class Meta:
        ordering = ["pk"]


class ClinicalService(models.Model):
    CLINIC = "clinic"
    REFERRAL = "referral"
    SCOPE_CHOICES = [(CLINIC, "Disponible en la clínica"), (REFERRAL, "Solicitar o derivar")]
    name = models.CharField("nombre", max_length=200, unique=True)
    scope = models.CharField("alcance", max_length=16, choices=SCOPE_CHOICES)
    active = models.BooleanField(default=True)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["scope", "position", "name"]

    def __str__(self):
        return self.name


def clinical_image_upload_to(instance, filename):
    suffix = filename.rsplit(".", 1)[-1].lower()
    return f"clinical_images/{uuid4().hex}.{suffix}"


class ClinicalImage(models.Model):
    entry = models.ForeignKey(ClinicalEntry, on_delete=models.PROTECT, related_name="images")
    original = models.FileField(upload_to=clinical_image_upload_to)
    eye = models.CharField("ojo", max_length=5, choices=[("OD", "Ojo derecho"), ("OI", "Ojo izquierdo"), ("both", "Ambos ojos")])
    caption = models.CharField("descripción", max_length=240, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)


class ImageAnnotation(models.Model):
    image = models.ForeignKey(ClinicalImage, on_delete=models.PROTECT, related_name="annotations")
    shapes = models.JSONField(default=list)
    note = models.CharField("observación de la imagen", max_length=2000, blank=True)
    revision = models.PositiveIntegerField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-revision"]
        constraints = [models.UniqueConstraint(fields=["image", "revision"], name="unique_image_annotation_revision")]


class RevenueEntry(models.Model):
    CASH = "cash"
    CARD = "card"
    TRANSFER = "transfer"
    OTHER = "other"
    PAYMENT_CHOICES = [(CASH, "Efectivo"), (CARD, "Tarjeta"), (TRANSFER, "Transferencia"), (OTHER, "Otro")]
    occurred_on = models.DateField("fecha", default=timezone.localdate)
    patient = models.ForeignKey(Patient, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="revenue_entries", verbose_name="paciente")
    concept = models.CharField("concepto", max_length=180)
    amount = models.DecimalField("importe", max_digits=10, decimal_places=2)
    payment_method = models.CharField("medio de pago", max_length=12, choices=PAYMENT_CHOICES)
    reference = models.CharField("referencia", max_length=100, blank=True)
    notes = models.CharField("nota administrativa", max_length=250, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                   related_name="created_revenue_entries")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_on", "-created_at"]
        verbose_name = "ingreso"
        verbose_name_plural = "ingresos"


class ActivityLog(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                              related_name="activity_logs")
    action = models.CharField(max_length=40)
    object_type = models.CharField(max_length=40)
    object_id = models.CharField(max_length=40, blank=True)
    summary = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        default_permissions = ("view",)
        verbose_name = "registro de actividad"
        verbose_name_plural = "registros de actividad"
