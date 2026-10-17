from django import template
from clinic.clinical_text import render_clinical_markdown

register = template.Library()


@register.filter
def condition_label(value):
    return {"hypertension": "Hipertensión arterial", "diabetes": "Diabetes (tipo no especificado)",
            "diabetes_type_1": "Diabetes mellitus tipo 1", "diabetes_type_2": "Diabetes mellitus tipo 2",
            "diabetes_gestational": "Diabetes mellitus gestacional", "tuberculosis": "Tuberculosis",
            "rheumatoid_arthritis": "Artritis reumatoide", "coagulation_disorders": "Trastornos de la coagulación",
            "glaucoma": "Glaucoma", "allergies": "Alergias", "drug_allergies": "RAMs / alergias medicamentosas", "other": "Otros"}.get(value, value)


@register.filter
def background_label(value):
    return {"general_history": "Antecedentes personales", "ocular_history": "Antecedentes oculares", "family_history": "Antecedentes familiares",
            "allergies": "Alergias", "drug_allergies": "Alergias medicamentosas", "other_history": "Otros antecedentes", "medications": "Medicación actual"}.get(value, value)


@register.filter
def optical_legacy_label(value):
    return {"pupillary_distance": "Distancia pupilar anterior (unidad no registrada)", "lens_type": "Tipo de lente", "material": "Material", "treatment": "Tratamiento del lente"}.get(value, value)


@register.filter
def clinical_markdown(value):
    return render_clinical_markdown(value)


@register.filter
def get_item(mapping, key):
    try:
        return mapping.get(key)
    except AttributeError:
        return None
