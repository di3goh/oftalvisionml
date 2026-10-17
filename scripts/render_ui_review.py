"""Render UI samples with synthetic data inside a disposable container."""
import os
from pathlib import Path
import sys
import tempfile
from contextlib import ExitStack

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
os.environ['DJANGO_DEBUG'] = '1'
if os.environ.get('DATABASE_URL'):
    raise RuntimeError('Run without DATABASE_URL or the application .env.')

import django
from django.conf import settings
from django.core.management import call_command

with tempfile.TemporaryDirectory(prefix='oftalvista-ui-') as temporary, ExitStack() as cleanup:
    output = Path(os.environ.get('UI_REVIEW_OUTPUT', '/review'))
    output.mkdir(parents=True, exist_ok=True)
    settings.DATABASES['default']['NAME'] = str(Path(temporary) / 'preview.sqlite3')
    settings.MEDIA_ROOT = Path(temporary) / 'media'
    settings.STATIC_ROOT = output / 'static'
    django.setup()
    from django.db import connections
    cleanup.callback(connections.close_all)
    from clinic import ml
    ml.MODEL_DIR = Path(temporary) / 'models'
    ml.MODEL_PATH = ml.MODEL_DIR / 'modelo_inasistencia.joblib'
    ml.LEGACY_DIR = ml.MODEL_DIR / 'legacy'
    ml.LEGACY_MODEL_PATH = ml.LEGACY_DIR / 'attendance.joblib'
    ml.LEGACY_META_PATH = ml.LEGACY_DIR / 'attendance.json'
    call_command('migrate', interactive=False, verbosity=0)
    call_command('collectstatic', interactive=False, verbosity=0)
    from django.contrib.auth import get_user_model
    from django.test import Client
    from django.urls import reverse
    from django.utils import timezone
    from clinic.models import Appointment, Patient, ClinicalEntry
    doctor = get_user_model().objects.create_superuser('doctora_demo', first_name='Elena')
    client = Client()
    client.force_login(doctor)
    today = timezone.localdate()
    for index, name in enumerate(('Paciente de ejemplo uno', 'Paciente con nombre largo de demostración', 'Paciente de ejemplo tres')):
        patient = Patient.objects.create(full_name=name, dni=f'0000300{index}', age=40)
        Appointment.objects.create(patient=patient, starts_at=timezone.localtime().replace(hour=9 + index, minute=0, second=0, microsecond=0))
    entry = ClinicalEntry.objects.create(patient=patient, reason='Consulta ficticia para revisar la interfaz', occurred_at=timezone.now(), professional_name='Dr. Anibal Olivera')
    samples = {
        'dashboard': reverse('dashboard'),
        'appointments': reverse('appointments') + '?day=' + today.isoformat(),
        'appointment-form': reverse('appointment_new') + '?day=2026-01-31',
        'patient-form': reverse('patient_new'),
        'clinical-form': reverse('clinical_entry_new', args=[patient.pk]),
        'empty-agenda': reverse('dashboard') + '?day=' + (today.replace(day=1)).isoformat(),
        'patients': reverse('patients'),
        'patients-empty': reverse('patients') + '?q=sin-coincidencias',
        'histories': reverse('clinical_histories'),
        'history': reverse('patient_history', args=[patient.pk]),
        'background-form': reverse('patient_history_edit', args=[patient.pk]),
        'print-queue': reverse('print_queue'),
        'print-form': reverse('print_job_new'),
        'revenue': reverse('revenue_entries'),
        'revenue-form': reverse('revenue_entry_new'),
        'activity': reverse('activity_logs'),
        'predictions': reverse('predictions'),
        'technical-password': reverse('technical_password'),
        'documents-optical': reverse('clinical_entry_documents', args=[entry.pk]) + '?type=optical',
        'documents-exams': reverse('clinical_entry_documents', args=[entry.pk]) + '?type=exams',
        'documents-medications': reverse('clinical_entry_documents', args=[entry.pk]) + '?type=medications',
        'clinical-images': reverse('clinical_entry_images', args=[entry.pk]),
    }
    for name, url in samples.items():
        response = client.get(url)
        if response.status_code != 200:
            raise RuntimeError(f'{name}: HTTP {response.status_code}')
        (output / f'{name}.html').write_bytes(response.content)
    print(f'Rendered {len(samples)} synthetic UI samples.')
    response = client.post(reverse('patient_new'), {'full_name': 'Paciente de prueba', 'dni': '123', 'phone_country': '+51'})
    if response.status_code != 200:
        raise RuntimeError('Invalid patient form should render errors.')
    (output / 'patient-errors.html').write_bytes(response.content)
    response = client.post(reverse('appointment_new'), {'patient': patient.pk, 'status': Appointment.SCHEDULED, 'starts_at_0': '', 'starts_at_1': ''})
    if response.status_code != 200:
        raise RuntimeError('Invalid appointment form should render errors.')
    (output / 'appointment-errors.html').write_bytes(response.content)
    (output / 'login.html').write_bytes(Client().get(reverse('login')).content)
