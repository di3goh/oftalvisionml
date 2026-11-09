from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("clinic", "0018_complete_ophthalmology_catalog")]
    operations = [migrations.RemoveConstraint(model_name="appointment", name="one_scheduled_appointment_per_start")]
