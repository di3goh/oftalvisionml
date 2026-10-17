from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("clinic", "0016_expand_medication_route")]
    operations = [
        migrations.AlterField(model_name="medication", name="generic_name", field=models.CharField("nombre genérico", max_length=160, blank=True)),
        migrations.AlterField(model_name="entrymedication", name="generic_name", field=models.CharField("nombre genérico", max_length=160, blank=True)),
        migrations.AddField(model_name="medication", name="category", field=models.CharField("categoría del documento fuente", max_length=160, blank=True)),
    ]
