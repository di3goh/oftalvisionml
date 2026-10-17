from django.db import migrations, models
import django.core.validators


def populate_remote_jids(apps, schema_editor):
    BookingConversation = apps.get_model("clinic", "BookingConversation")
    for conversation in BookingConversation.objects.all().iterator():
        digits = (conversation.phone or "").lstrip("+")
        conversation.remote_jid = f"{digits}@s.whatsapp.net"
        conversation.save(update_fields=["remote_jid"])


class Migration(migrations.Migration):
    dependencies = [("clinic", "0010_whatsappeventlog_technicalaccesscredential")]

    operations = [
        migrations.AddField(
            model_name="bookingconversation",
            name="remote_jid",
            field=models.CharField(max_length=80, null=True),
        ),
        migrations.AlterField(
            model_name="bookingconversation",
            name="phone",
            field=models.CharField(
                blank=True,
                db_index=True,
                max_length=16,
                null=True,
                validators=[django.core.validators.RegexValidator(
                    "^\\+[1-9]\\d{7,14}$",
                    "Use formato internacional, por ejemplo +51987654321.",
                )],
            ),
        ),
        migrations.RunPython(populate_remote_jids, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="bookingconversation",
            name="remote_jid",
            field=models.CharField(max_length=80, unique=True),
        ),
    ]
