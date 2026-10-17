from django.db import migrations


# Starter subset of ICD-10-WHO 2019, verified against BfArM's official publication.
# This is not a complete catalogue and does not infer a patient's diagnosis.
DIAGNOSES = [
    ("H25.0", "Catarata senil incipiente", "cataract"),
    ("H25.1", "Catarata nuclear senil", "cataract"),
    ("H25.9", "Catarata senil, no especificada", "cataract"),
    ("H26.9", "Catarata, no especificada", "cataract"),
    ("H52.0", "Hipermetropía", "refraction"),
    ("H52.1", "Miopía", "refraction"),
    ("H52.2", "Astigmatismo", "refraction"),
    ("H52.3", "Anisometropía y aniseiconía", "refraction"),
    ("H52.4", "Presbicia", "refraction"),
    ("H52.7", "Trastorno de refracción, no especificado", "refraction"),
    ("H40.0", "Sospecha de glaucoma", "other"),
    ("H40.1", "Glaucoma primario de ángulo abierto", "other"),
    ("H40.2", "Glaucoma primario de ángulo cerrado", "other"),
]


def seed(apps, schema_editor):
    Diagnosis = apps.get_model("clinic", "Diagnosis")
    for code, name, category in DIAGNOSES:
        Diagnosis.objects.using(schema_editor.connection.alias).get_or_create(code=code, defaults={"name": name, "category": category})


def seed_saved_medications(apps, schema_editor):
    Medication = apps.get_model("clinic", "Medication")
    Document = apps.get_model("clinic", "ClinicalDocument")
    alias = schema_editor.connection.alias
    for document in Document.objects.using(alias).filter(document_type="medications").only("payload").iterator():
        payload = document.payload if isinstance(document.payload, dict) else {}
        rows = payload.get("medications") or [payload]
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            name = row.get("generic_name") or row.get("medication", "")
            brand, presentation = row.get("brand", ""), row.get("presentation", "")
            if not all(isinstance(value, str) for value in (name, brand, presentation)):
                continue
            name, brand, presentation = name.strip(), brand.strip(), presentation.strip()
            if name and len(name) <= 160 and len(brand) <= 160 and len(presentation) <= 240:
                Medication.objects.using(alias).get_or_create(generic_name=name, brand=brand, presentation=presentation)


class Migration(migrations.Migration):
    dependencies = [("clinic", "0012_structured_clinical_workflow")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop), migrations.RunPython(seed_saved_medications, migrations.RunPython.noop)]
