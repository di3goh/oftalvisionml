from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("clinic", "0014_clinical_services_medication_details")]
    operations = [
        migrations.RemoveConstraint(model_name="medication", name="unique_medication_presentation"),
        migrations.AddConstraint(model_name="medication", constraint=models.UniqueConstraint(
            fields=("generic_name", "brand", "composition", "quantity", "presentation", "route"),
            name="unique_medication_catalog_item")),
    ]
