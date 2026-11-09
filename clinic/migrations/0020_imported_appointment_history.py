from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('clinic', '0019_allow_simultaneous_appointments')]
    operations = [
        migrations.AddField(model_name='appointment', name='imported_prior_appointments', field=models.PositiveIntegerField(blank=True, null=True)),
        migrations.AddField(model_name='appointment', name='imported_prior_missed', field=models.PositiveIntegerField(blank=True, null=True)),
    ]
