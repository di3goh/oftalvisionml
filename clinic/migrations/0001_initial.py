import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models
import django.core.validators

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="Patient", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("full_name", models.CharField(max_length=160, verbose_name="nombre completo")),
            ("phone", models.CharField(blank=True, max_length=16, validators=[django.core.validators.RegexValidator("^\\+[1-9]\\d{7,14}$", "Use formato internacional, por ejemplo +51987654321.")], verbose_name="WhatsApp")),
            ("whatsapp_opt_in", models.BooleanField(default=False, verbose_name="aceptó recordatorios por WhatsApp")),
            ("notes", models.TextField(blank=True, verbose_name="notas administrativas")),
            ("created_at", models.DateTimeField(auto_now_add=True)),
        ], options={"ordering": ["full_name"]}),
        migrations.CreateModel(name="Appointment", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("starts_at", models.DateTimeField(verbose_name="fecha y hora")),
            ("booked_at", models.DateTimeField(default=django.utils.timezone.now, verbose_name="fecha de reserva")),
            ("status", models.CharField(choices=[("scheduled", "Programada"), ("attended", "Asistió"), ("missed", "No asistió"), ("cancelled", "Cancelada")], default="scheduled", max_length=12, verbose_name="estado")),
            ("reason", models.CharField(blank=True, max_length=160, verbose_name="motivo breve")),
            ("risk_probability", models.FloatField(blank=True, null=True)),
            ("risk_source", models.CharField(blank=True, max_length=20)),
            ("reminder_sent_at", models.DateTimeField(blank=True, null=True)),
            ("reminder_message_id", models.CharField(blank=True, max_length=150)),
            ("reminder_error", models.CharField(blank=True, max_length=250)),
            ("reminder_attempts", models.PositiveSmallIntegerField(default=0)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("created_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ("patient", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="appointments", to="clinic.patient")),
        ], options={"ordering": ["starts_at"]}),
        migrations.AddIndex(model_name="appointment", index=models.Index(fields=["status", "starts_at"], name="clinic_appo_status_2d3472_idx")),
    ]
