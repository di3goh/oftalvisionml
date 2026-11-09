"""Render UI samples with synthetic data inside a disposable container."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
from contextlib import ExitStack
from unittest.mock import patch
from io import BytesIO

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
    # The review directory is disposable: clear stale compiled assets so every
    # screenshot exercises the CSS produced by the current source tree.
    call_command('collectstatic', interactive=False, verbosity=0, clear=True)
    shutil.copy2(Path(__file__).resolve().parent.parent / 'static' / 'app.css', output / 'static' / 'app.css')
    from django.contrib.auth import get_user_model
    from django.test import Client
    from django.urls import reverse
    from django.utils import timezone
    from clinic.models import Appointment, Patient, ClinicalEntry
    from clinic.models import ClinicalImage, TechnicalAccessCredential, WhatsAppEventLog
    from django.core.files.base import ContentFile
    from django.contrib.auth.hashers import make_password
    from clinic.technical_access import unlock_technical_access
    from PIL import Image, ImageDraw
    doctor = get_user_model().objects.create_superuser('doctora_demo', first_name='Elena')
    client = Client()
    client.force_login(doctor)
    today = timezone.localdate()
    for index, name in enumerate(('Paciente de ejemplo uno', 'Paciente con nombre largo de demostración', 'Paciente de ejemplo tres')):
        patient = Patient.objects.create(full_name=name, dni=f'0000300{index}', age=40)
        Appointment.objects.create(patient=patient, starts_at=timezone.localtime().replace(hour=0 if index == 0 else 9 + index, minute=0, second=0, microsecond=0))
    entry = ClinicalEntry.objects.create(patient=patient, reason='Consulta ficticia para revisar la interfaz', occurred_at=timezone.now(), professional_name='Dr. Anibal Olivera')
    samples = {
        'dashboard': reverse('dashboard'),
        'appointments': reverse('appointments') + '?day=' + today.isoformat(),
        'appointment-form': reverse('appointment_new') + '?day=2026-01-31',
        'patient-form': reverse('patient_new'),
        'clinical-form': reverse('clinical_entry_new', args=[patient.pk]),
        'clinical-control': reverse('clinical_entry_new', args=[patient.pk]) + '?mode=control',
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
    (output / 'login-errors.html').write_bytes(Client().post(reverse('login'), {}).content)

    # Extend coverage without contacting Evolution or touching real clinical data.
    for name, state, active in [('whatsapp-connected', 'open', True),
                                 ('whatsapp-disconnected', 'close', False),
                                 ('whatsapp-missing', 'missing', False)]:
        with patch('clinic.views.connection', return_value=state), patch('clinic.views.webhook_status', return_value=active):
            response = client.get(reverse('whatsapp_connection'))
        assert response.status_code == 200, name
        (output / f'{name}.html').write_bytes(response.content)

    credential = TechnicalAccessCredential.objects.create(password_hash=make_password(None), updated_by=doctor)
    (output / 'technical-access.html').write_bytes(client.get(reverse('technical_access')).content)
    session = client.session
    unlock_technical_access(session, credential)
    session.save()
    client.cookies[settings.SESSION_COOKIE_NAME] = session.session_key
    for level, code in [(WhatsAppEventLog.SUCCESS, WhatsAppEventLog.REPLY_ACCEPTED),
                        (WhatsAppEventLog.WARNING, WhatsAppEventLog.CONTACT_UNRESOLVED),
                        (WhatsAppEventLog.ERROR, WhatsAppEventLog.REPLY_FAILED)]:
        WhatsAppEventLog.objects.create(level=level, code=code, summary='Evento ficticio para revisar la presentación y sus acciones.', contact_hint='***000')
    with patch('clinic.views.connection', return_value='open'), patch('clinic.views.webhook_status', return_value=True):
        response = client.get(reverse('technical_dashboard'))
    assert response.status_code == 200, 'technical-dashboard'
    (output / 'technical-dashboard.html').write_bytes(response.content)

    # A labelled blank image exercises the annotation toolbar, never a patient image.
    sample_image = Image.new('RGB', (900, 520), '#edf1f0')
    draw = ImageDraw.Draw(sample_image)
    draw.rectangle((30, 30, 870, 490), outline='#6f6f6f', width=2)
    draw.text((350, 250), 'IMAGEN DE PRUEBA - SIN DATOS CLINICOS', fill='#393939')
    buffer = BytesIO()
    sample_image.save(buffer, format='PNG')
    (output / 'review-image.png').write_bytes(buffer.getvalue())
    image = ClinicalImage.objects.create(entry=entry, eye='OD', caption='Imagen ficticia de revisión',
                                         original=ContentFile(buffer.getvalue(), name='review.png'), created_by=doctor)
    response = client.get(reverse('clinical_image_annotate', args=[image.pk]))
    assert response.status_code == 200, 'clinical-annotation'
    content = response.content.decode().replace(reverse('clinical_image_original', args=[image.pk]), '/review-image.png')
    (output / 'clinical-annotation.html').write_text(content, encoding='utf-8')
    print('Added login errors, three WhatsApp states, technical access/dashboard and image annotation.')

    from clinic.models import PrintJob, RevenueEntry, ClinicalDocument
    from reportlab.pdfgen import canvas
    from base64 import b64encode
    pdf = BytesIO()
    sheet = canvas.Canvas(pdf)
    sheet.drawString(40, 780, 'DOCUMENTO FICTICIO PARA REVISION DE INTERFAZ')
    sheet.save()
    for status in [PrintJob.PENDING, PrintJob.PRINTING, PrintJob.PRINTED, PrintJob.FAILED]:
        PrintJob.objects.create(title='Documento de ejemplo con nombre largo para comprobar acciones',
                                patient=patient, document=ContentFile(pdf.getvalue(), name='review.pdf'),
                                original_filename='review.pdf', target_floor=2, status=status, created_by=doctor)
    RevenueEntry.objects.create(patient=patient, concept='Consulta ficticia de revisión visual', amount='120.00',
                                payment_method=RevenueEntry.CASH, created_by=doctor)
    ClinicalDocument.objects.create(entry=entry, patient=patient, document_type=ClinicalDocument.OPTICAL,
                                    status=ClinicalDocument.GENERATED, pdf=ContentFile(pdf.getvalue(), name='sample.pdf'), created_by=doctor)
    extra_samples = {
        'print-queue-populated': reverse('print_queue'),
        'revenue-populated': reverse('revenue_entries'),
        'clinical-images-populated': reverse('clinical_entry_images', args=[entry.pk]),
        'documents-consultation': reverse('clinical_entry_documents', args=[entry.pk]) + '?type=consultation',
        'documents-medical-leave': reverse('clinical_entry_documents', args=[entry.pk]) + '?type=medical_leave',
        'documents-optical-sale': reverse('clinical_entry_documents', args=[entry.pk]) + '?type=optical_sale',
    }
    for name, url in extra_samples.items():
        response = client.get(url)
        assert response.status_code == 200, name
        content = response.content.decode().replace(reverse('clinical_image_original', args=[image.pk]), '/review-image.png')
        (output / f'{name}.html').write_text(content, encoding='utf-8')
    with patch('clinic.views.connection', return_value='close'), patch('clinic.views.webhook_status', return_value=False), patch('clinic.views.connect', return_value='data:image/png;base64,' + b64encode(buffer.getvalue()).decode()):
        response = client.post(reverse('whatsapp_connection'), {'action': 'connect'})
    assert response.status_code == 200
    (output / 'whatsapp-qr.html').write_bytes(response.content)
    with patch('clinic.views.connection', side_effect=ValueError('Synthetic service failure')):
        response = client.get(reverse('whatsapp_connection'))
    assert response.status_code == 200
    (output / 'whatsapp-unavailable.html').write_bytes(response.content)
    print('Added populated lists, all six document types, QR layout and service error state.')
