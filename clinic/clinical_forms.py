"""Validated clinical document payloads; no medical advice is generated here."""
import json
import math
from decimal import Decimal
from io import BytesIO
from PIL import Image, UnidentifiedImageError
from django import forms
from django.forms import formset_factory, BaseFormSet
from .models import ClinicalImage, ClinicalService, DIAGNOSIS_CATEGORIES

PROFESSIONAL_CHOICES = [
    ("Dr. Anibal Olivera", "Dr. Anibal Olivera"),
    ("Dra. Rayzza Yesenia Oliveros Chavez", "Dra. Rayzza Yesenia Oliveros Chavez"),
]

class ProfessionalChoiceField(forms.ChoiceField):
    """Visible roster with compatibility for legacy historical snapshots."""
    def valid_value(self, value):
        return super().valid_value(value) or bool(str(value or '').strip())


LENS_TYPES = [(v, v) for v in ["Monofocal", "Bifocal", "Progresivo", "Ocupacional", "Otro"]]
LENS_TREATMENTS = [(v, v) for v in ["Antirreflejo", "Filtro UV", "Fotocromático", "Polarizado", "Endurecido", "Filtro de luz azul", "Otro"]]


class MedicationForm(forms.Form):
    generic_name = forms.CharField(label="Nombre genérico (si se conoce)", required=False, max_length=160, widget=forms.TextInput(attrs={"data-medication-name": ""}))
    brand = forms.CharField(label="Marca comercial", max_length=160, required=False, widget=forms.TextInput(attrs={"data-medication-brand": ""}))
    composition = forms.CharField(label="Composición", max_length=500, required=False)
    quantity = forms.CharField(label="Cantidad", max_length=120, required=False)
    presentation = forms.CharField(label="Presentación / descripción", max_length=240, required=False, widget=forms.TextInput(attrs={"data-medication-presentation": ""}))
    dose = forms.CharField(label="Dosis", max_length=160, required=False)
    frequency = forms.CharField(label="Frecuencia", max_length=160, required=False)
    duration = forms.CharField(label="Duración", max_length=160, required=False)
    route = forms.CharField(label="Vía de administración", max_length=80, required=False, widget=forms.TextInput(attrs={"placeholder": "Ej. oftálmica, oral, tópica…"}))
    instructions = forms.CharField(label="Indicaciones", max_length=1000, required=False, widget=forms.Textarea(attrs={"rows": 2}))

    def clean(self):
        cleaned = super().clean()
        if not any(cleaned.get(key) for key in ("generic_name", "brand", "composition")):
            self.add_error("generic_name", "Identifica el medicamento con su nombre genérico, marca o composición. Completa solo los datos conocidos.")
        return cleaned


class MedicationFormSet(BaseFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        self.rows = [f.cleaned_data for f in self.forms if f.cleaned_data and not f.cleaned_data.get("DELETE")]


MedicationSet = formset_factory(MedicationForm, formset=MedicationFormSet, extra=1, can_delete=True,
                                max_num=12, validate_max=True, absolute_max=12)


def medication_formset(data=None, initial=None):
    if initial:
        initial = [{**row, "generic_name": row.get("generic_name") or row.get("medication", ""),
                    "route": {"Oftalmica": "Oftálmica", "Topica": "Tópica"}.get(row.get("route", ""), row.get("route", ""))} for row in initial]
    # Accept the existing repeated-field request format as well as the new formset.
    if data is not None and "medications-TOTAL_FORMS" not in data:
        data = data.copy()
        fields = {"generic_name": "medication", "brand": "brand", "composition": "composition", "quantity": "quantity", "presentation": "presentation", "dose": "dose",
                  "frequency": "frequency", "duration": "duration", "route": "route", "instructions": "medication_instructions"}
        count = max([len(data.getlist(v)) for v in fields.values()] + [0])
        data["medications-TOTAL_FORMS"] = str(count)
        data["medications-INITIAL_FORMS"] = "0"
        for name, legacy in fields.items():
            for index, value in enumerate(data.getlist(legacy)):
                if name == "route":
                    value = {"Oftalmica": "Oftálmica", "Topica": "Tópica"}.get(value, value)
                data[f"medications-{index}-{name}"] = value
    return MedicationSet(data=data, initial=initial, prefix="medications")


class SignedDecimalInput(forms.TextInput):
    def format_value(self, value):
        if value not in (None, ""):
            try:
                return f"{Decimal(str(value)):+.2f}"
            except Exception:
                pass
        return super().format_value(value)


class SignedDecimalField(forms.DecimalField):
    def to_python(self, value):
        if isinstance(value, str):
            value = value.strip().replace(",", ".")
        return super().to_python(value)


class ClinicalDocumentForm(forms.Form):
    professional_name = ProfessionalChoiceField(label="Profesional que firma", choices=PROFESSIONAL_CHOICES,
                                                 required=False, initial=PROFESSIONAL_CHOICES[0][0])
    target_floor = forms.ChoiceField(label="Piso de impresión", choices=[("1", "Primer piso"), ("2", "Segundo piso"), ("3", "Tercer piso")], initial="2", required=False)

    def __init__(self, *args, document_type, **kwargs):
        super().__init__(*args, **kwargs)
        self.document_type = document_type
        text = lambda label, rows=3: forms.CharField(label=label, max_length=3000, required=False, widget=forms.Textarea(attrs={"rows": rows}))
        short = lambda label: forms.CharField(label=label, max_length=240, required=False)
        if document_type == "exams":
            self.fields.update(exam_type=short("Examen"), indication=text("Indicación clínica"),
                               priority=forms.ChoiceField(label="Prioridad", choices=[("Normal", "Normal"), ("Urgente", "Urgente")]), observations=text("Observaciones"))
            services = list(ClinicalService.objects.filter(active=True))
            self.service_names = {str(service.pk): service for service in services}
            self.fields["services"] = forms.MultipleChoiceField(label="Exámenes y procedimientos", required=False,
                choices=[(str(service.pk), service.name) for service in services], widget=forms.MultipleHiddenInput())
            self.fields["services"].initial = []
            self.fields["other_service"] = short("Otro estudio o procedimiento")
        elif document_type == "medications":
            self.fields.update(diagnosis=text("Diagnóstico y CIE-10", 2), instructions=text("Indicaciones generales"), warnings=text("Advertencias / alergias", 2))
        elif document_type == "optical":
            for eye, label in [("right", "OD"), ("left", "OI")]:
                for param, title in [("sphere", "Esfera"), ("cylinder", "Cilindro"), ("add", "Adición")]:
                    self.fields[f"{eye}_{param}"] = SignedDecimalField(label=f"{title} {label}", required=False, max_digits=5, decimal_places=2,
                        min_value=Decimal("-99.99"), max_value=Decimal("99.99"), widget=SignedDecimalInput(attrs={"inputmode": "decimal", "data-signed-decimal": ""}))
                self.fields[f"{eye}_axis"] = forms.TypedChoiceField(label=f"Eje {label}", required=False, coerce=int, empty_value=None,
                    choices=[("", "Sin registrar")] + [(str(i), f"{i}°") for i in range(181)])
                self.fields[f"{eye}_pupillary_distance"] = forms.DecimalField(label=f"Distancia pupilar {label} (cm)", required=False,
                    max_digits=4, decimal_places=2, min_value=Decimal("0.01"), max_value=Decimal("10"))
                self.fields[f"{eye}_lens_type"] = forms.ChoiceField(label=f"Tipo de lente {label}", required=False, choices=[("", "Seleccionar")] + LENS_TYPES)
                self.fields[f"{eye}_treatments"] = forms.MultipleChoiceField(label=f"Tratamientos del lente {label}", required=False, choices=LENS_TREATMENTS,
                    widget=forms.SelectMultiple(attrs={"size": "6"}))
                self.fields[f"{eye}_material"] = short(f"Material {label}")
                self.fields[f"{eye}_material"].help_text = "Escribe el material indicado. Las opciones del consultorio se podrán definir después."
            self.fields["observations"] = text("Observaciones")
        elif document_type == "consultation":
            self.fields.update(format=forms.ChoiceField(label="Formato de constancia", choices=[("full", "Completo: motivo y sugerencias"), ("brief", "Resumido: diagnóstico")]),
                consultation_summary=text("Motivo de consulta"), diagnosis=text("Diagnóstico y CIE-10", 2), instructions=text("Sugerencias"))
        elif document_type == "medical_leave":
            self.fields.update(diagnosis=text("Motivo / diagnóstico", 2), leave_days=forms.IntegerField(label="Días de descanso", min_value=1, max_value=30),
                leave_start=forms.DateField(label="Inicio", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")),
                leave_end=forms.DateField(label="Fin", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")), instructions=text("Indicaciones"))
        else:
            self.fields.update(product_description=short("Producto o servicio"), amount=forms.DecimalField(label="Importe referencial (S/)", max_digits=10, decimal_places=2, min_value=0, required=False),
                delivery_date=forms.DateField(label="Fecha de entrega", required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")), observations=text("Observaciones"))
        # Optional choices may be absent in requests from the previous UI.
        for name, default in [("priority", "Normal"), ("format", "full")]:
            if name in self.fields and self.is_bound and not self.data.get(name):
                self.data = self.data.copy()
                self.data[name] = default

    def clean(self):
        cleaned = super().clean()
        if self.document_type == "exams":
            selected = cleaned.get("services", [])
            if any(key not in self.service_names for key in selected):
                self.add_error("services", "Actualiza la página y vuelve a seleccionar del catálogo.")
            if not (selected or cleaned.get("other_service") or cleaned.get("exam_type")):
                self.add_error("services", "Selecciona al menos un estudio o escribe otro.")
        if self.document_type == "optical" and not any(cleaned.get(f"{eye}_{p}") is not None for eye in ["right", "left"] for p in ["sphere", "cylinder", "add"]):
            raise forms.ValidationError("Registra al menos una medida óptica para guardar la receta.")
        if self.document_type == "medical_leave" and cleaned.get("leave_start") and cleaned.get("leave_end"):
            if cleaned["leave_end"] < cleaned["leave_start"]:
                self.add_error("leave_end", "El fin no puede ser anterior al inicio.")
        if self.document_type == "consultation":
            field = "diagnosis" if cleaned.get("format") == "brief" else "consultation_summary"
            if not cleaned.get(field):
                self.add_error(field, "Completa el diagnóstico para el formato resumido o el motivo para el formato completo.")
        return cleaned

    def payload(self):
        values = {k: v for k, v in self.cleaned_data.items() if k != "target_floor"}
        if self.document_type == "exams":
            values["selected_services"] = [
                {"name": self.service_names[key].name, "scope": self.service_names[key].scope,
                 "scope_label": self.service_names[key].get_scope_display()}
                for key in values.pop("services", []) if key in self.service_names
            ]
            if values.get("other_service"):
                values["selected_services"].append({"name": values["other_service"], "scope": "other", "scope_label": "Otro solicitado"})
            if values["selected_services"]:
                values["exam_type"] = ", ".join(service["name"] for service in values["selected_services"])
        for key, value in list(values.items()):
            if isinstance(value, Decimal):
                values[key] = f"{value:+.2f}" if key.endswith(("_sphere", "_cylinder", "_add")) else f"{value:.2f}"
            elif hasattr(value, "isoformat"):
                values[key] = value.isoformat()
            elif value is None:
                values[key] = ""
        return values


class ClinicalImageForm(forms.ModelForm):
    class Meta:
        model = ClinicalImage
        fields = ["original", "eye", "caption"]
        labels = {"original": "Imagen del ojo (JPEG o PNG)"}
        widgets = {"original": forms.FileInput(attrs={"accept": "image/jpeg,image/png"})}

    def clean_original(self):
        upload = self.cleaned_data["original"]
        if upload.size > 10 * 1024 * 1024:
            raise forms.ValidationError("La imagen no puede superar 10 MB.")
        suffix = upload.name.rsplit(".", 1)[-1].lower()
        if suffix not in ("png", "jpg", "jpeg"):
            raise forms.ValidationError("Usa una imagen JPEG o PNG.")
        try:
            with Image.open(BytesIO(upload.read())) as im:
                if im.format not in ("PNG", "JPEG") or im.width * im.height > 20_000_000:
                    raise ValueError()
                expected = "PNG" if suffix == "png" else "JPEG"
                if im.format != expected:
                    raise ValueError()
                im.verify()
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning):
            raise forms.ValidationError("La imagen no es válida o supera 20 megapíxeles.")
        finally:
            upload.seek(0)
        return upload


class AnnotationForm(forms.Form):
    shapes = forms.CharField(widget=forms.HiddenInput, max_length=250000, initial="[]")
    note = forms.CharField(label="Observación de la imagen", max_length=2000, required=False, widget=forms.Textarea(attrs={"rows": 3}))
    revision = forms.IntegerField(min_value=0, widget=forms.HiddenInput, initial=0)

    def clean_shapes(self):
        try:
            shapes = json.loads(self.cleaned_data["shapes"])
            if not isinstance(shapes, list) or len(shapes) > 200:
                raise ValueError()
            clean = []
            for shape in shapes:
                if not isinstance(shape, dict) or shape.get("type") not in ("pen", "rect", "ellipse", "text"):
                    raise ValueError()
                points = shape.get("points")
                if not isinstance(points, list) or not 1 <= len(points) <= 2000:
                    raise ValueError()
                for point in points:
                    if not isinstance(point, list) or len(point) != 2 or not all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1 for v in point):
                        raise ValueError()
                color = shape.get("color", "#ef4444")
                if color not in ("#ef4444", "#22c55e", "#3b82f6", "#facc15"):
                    raise ValueError()
                text = shape.get("text", "")
                if not isinstance(text, str) or len(text) > 240:
                    raise ValueError()
                clean.append({"type": shape["type"], "points": points, "color": color, "text": text})
            return clean
        except (ValueError, TypeError, KeyError, RecursionError):
            raise forms.ValidationError("Las anotaciones no tienen un formato válido. Recarga la imagen y vuelve a intentarlo.")
