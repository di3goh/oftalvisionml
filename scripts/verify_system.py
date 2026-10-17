"""Run checks in an isolated container; never pass the application's .env."""
import os
from pathlib import Path
import sys
import tempfile
from contextlib import ExitStack

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
os.environ.setdefault('DJANGO_DEBUG', '1')

from django.conf import settings
from django.core.management import call_command
import django

with tempfile.TemporaryDirectory(prefix='oftalvista-check-') as temporary, ExitStack() as cleanup:
    settings.STATIC_ROOT = Path(temporary) / 'static'
    settings.MEDIA_ROOT = Path(temporary) / 'media'
    if not os.environ.get('DATABASE_URL'):
        settings.DATABASES['default']['NAME'] = str(Path(temporary) / 'checks.sqlite3')
    django.setup()
    from django.db import connections
    cleanup.callback(connections.close_all)
    from clinic import ml
    ml.MODEL_DIR = Path(temporary) / 'models'
    ml.MODEL_PATH = ml.MODEL_DIR / 'modelo_inasistencia.joblib'
    ml.LEGACY_DIR = ml.MODEL_DIR / 'legacy'
    ml.LEGACY_MODEL_PATH = ml.LEGACY_DIR / 'attendance.joblib'
    ml.LEGACY_META_PATH = ml.LEGACY_DIR / 'attendance.json'
    call_command('collectstatic', interactive=False, verbosity=0)
    call_command('check')
    call_command('makemigrations', check=True, dry_run=True, verbosity=1)
    call_command('test', *sys.argv[1:], interactive=False, verbosity=1)
