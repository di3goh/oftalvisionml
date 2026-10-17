from django.db import migrations, models


CLINIC_SERVICES = [
    "Tomografía de coherencia óptica — Mácula",
    "Tomografía de coherencia óptica — Nervio óptico",
    "Tomografía de coherencia óptica — Segmento anterior",
    "Tomografía de coherencia óptica — Ángulo",
    "Campo visual computarizado",
    "Biometría axial — Control de miopía",
    "Biometría para cálculo de LIO",
    "Microscopía especular",
    "Ecografía ocular",
    "Fotografía clínica — Retinografía",
    "Topografía corneal",
    "Oftalmoscopia indirecta",
    "Paquimetría",
    "Gonioscopia",
]

REFERRAL_SERVICES = [
    "Estudio de pestañas para Demodex",
    "Cirugía de chalazión",
    "Estudio completo de ojo seco",
    "Cirugía de catarata",
    "Facoemulsificación",
    "MINIMUC",
    "Exploración de vías lagrimales",
    "Iridotomía — YAG láser",
    "Fotocoagulación — Argón láser",
    "Trabeculoplastia selectiva láser — SLT",
    "Aplicación IV de Avastin",
    "Cirugía de pterigión",
    "Plastia con sutura",
    "Plasma con adhesivo tisular",
]


def seed_services(apps, schema_editor):
    Service = apps.get_model("clinic", "ClinicalService")
    for scope, names in (("clinic", CLINIC_SERVICES), ("referral", REFERRAL_SERVICES)):
        for position, name in enumerate(names):
            Service.objects.update_or_create(name=name, defaults={"scope": scope, "position": position, "active": True})


def remove_services(apps, schema_editor):
    apps.get_model("clinic", "ClinicalService").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("clinic", "0013_initial_diagnosis_catalog")]
    operations = [
        migrations.AddField(model_name="medication", name="composition", field=models.CharField(blank=True, max_length=500, verbose_name="composición")),
        migrations.AddField(model_name="medication", name="quantity", field=models.CharField(blank=True, max_length=120, verbose_name="cantidad")),
        migrations.AddField(model_name="medication", name="route", field=models.CharField(blank=True, max_length=80, verbose_name="vía de administración")),
        migrations.AddField(model_name="entrymedication", name="composition", field=models.CharField(blank=True, max_length=500, verbose_name="composición")),
        migrations.AddField(model_name="entrymedication", name="quantity", field=models.CharField(blank=True, max_length=120, verbose_name="cantidad")),
        migrations.AlterField(model_name="medicalhistory", name="drug_allergies", field=models.TextField(blank=True, max_length=2000, verbose_name="RAMs (reacciones adversas a medicamentos)")),
        migrations.CreateModel(name="ClinicalService", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("name", models.CharField(max_length=200, unique=True, verbose_name="nombre")),
            ("scope", models.CharField(choices=[("clinic", "Disponible en la clínica"), ("referral", "Solicitar o derivar")], max_length=16, verbose_name="alcance")),
            ("active", models.BooleanField(default=True)), ("position", models.PositiveSmallIntegerField(default=0)),
        ], options={"ordering": ["scope", "position", "name"]}),
        migrations.RunPython(seed_services, remove_services),
    ]
