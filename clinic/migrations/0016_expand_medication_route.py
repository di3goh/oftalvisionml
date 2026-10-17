from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("clinic", "0015_medication_catalog_uniqueness")]
    operations = [migrations.AlterField(
        model_name="entrymedication", name="route",
        field=models.CharField(blank=True, max_length=80, verbose_name="vía"),
    )]
