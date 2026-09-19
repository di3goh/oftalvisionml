import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("clinic", "0009_patient_registered_sex_appointment_booking_channel_and_risk_level"),
    ]

    operations = [
        migrations.CreateModel(
            name="TechnicalAccessCredential",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("key", models.CharField(default="whatsapp-diagnostics", editable=False, max_length=40, unique=True)),
                ("password_hash", models.CharField(max_length=128)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("updated_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL,
                                                  related_name="updated_technical_credentials", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "credencial de acceso técnico",
                "verbose_name_plural": "credenciales de acceso técnico",
                "default_permissions": (),
            },
        ),
        migrations.CreateModel(
            name="WhatsAppEventLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("level", models.CharField(choices=[("success", "Correcto"), ("info", "Informativo"), ("warning", "Advertencia"), ("error", "Error")], max_length=10)),
                ("code", models.CharField(choices=[("reply_accepted", "Respuesta aceptada por Evolution"), ("reply_failed", "Evolution rechazó o no confirmó la respuesta"), ("duplicate", "Evento duplicado"), ("ignored_event", "Evento no procesable"), ("wrong_instance", "Instancia distinta"), ("malformed_payload", "Evento incompleto o inválido"), ("ignored_group", "Mensaje de grupo ignorado"), ("ignored_broadcast", "Difusión o estado ignorado"), ("contact_unresolved", "Contacto no resoluble"), ("unsupported_content", "Contenido no compatible"), ("processing_error", "Error interno del bot")], max_length=32)),
                ("summary", models.CharField(max_length=220)),
                ("contact_hint", models.CharField(blank=True, max_length=12)),
                ("message_fingerprint", models.CharField(blank=True, max_length=64)),
                ("error_type", models.CharField(blank=True, max_length=80)),
                ("resolution_note", models.CharField(blank=True, max_length=200)),
                ("resolved_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("inbound_message", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                                       related_name="diagnostic_events", to="clinic.inboundwhatsappmessage")),
                ("resolved_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                                   related_name="resolved_whatsapp_events", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "evento técnico de WhatsApp",
                "verbose_name_plural": "eventos técnicos de WhatsApp",
                "ordering": ["-created_at", "-pk"],
                "default_permissions": (),
                "permissions": [("access_technical_dashboard", "Puede acceder al diagnóstico técnico")],
                "indexes": [
                    models.Index(fields=["level", "created_at"], name="clinic_wa_level_created_idx"),
                    models.Index(fields=["code", "created_at"], name="clinic_wa_code_created_idx"),
                ],
            },
        ),
    ]
