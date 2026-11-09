import json
import os
import subprocess
import sys

from django.test import SimpleTestCase


class DeploymentSettingsTests(SimpleTestCase):
    def settings_for(self, **changes):
        environment = os.environ.copy()
        environment.update({
            'DJANGO_SECRET_KEY': 'test-only-secret-not-for-deployment',
            'DJANGO_DEBUG': '0',
            'DJANGO_ALLOWED_HOSTS': 'example.invalid, localhost',
            'DJANGO_CSRF_TRUSTED_ORIGINS': 'https://example.invalid, https://other.invalid',
            'DJANGO_SECURE_COOKIES': '0',
            'DJANGO_TRUST_PROXY_HEADER': '0',
        })
        environment.update(changes)
        code = (
            'import json; from config import settings as s; '
            'print(json.dumps([s.ALLOWED_HOSTS, s.CSRF_TRUSTED_ORIGINS, '
            'getattr(s,"SECURE_PROXY_SSL_HEADER",None), '
            'getattr(s,"SESSION_COOKIE_SECURE",False), '
            'getattr(s,"CSRF_COOKIE_SECURE",False), '
            'getattr(s,"SECURE_SSL_REDIRECT",False)]))'
        )
        result = subprocess.run([sys.executable, '-c', code], env=environment,
                                check=True, capture_output=True, text=True)
        return json.loads(result.stdout)

    def test_proxy_is_not_trusted_by_default(self):
        hosts, origins, proxy, session, csrf, redirect = self.settings_for()
        self.assertEqual(hosts, ['example.invalid', 'localhost'])
        self.assertEqual(origins, ['https://example.invalid', 'https://other.invalid'])
        self.assertIsNone(proxy)
        self.assertFalse(session or csrf or redirect)

    def test_explicit_https_and_trusted_proxy(self):
        _, _, proxy, session, csrf, redirect = self.settings_for(
            DJANGO_SECURE_COOKIES='1', DJANGO_TRUST_PROXY_HEADER='1')
        self.assertEqual(proxy, ['HTTP_X_FORWARDED_PROTO', 'https'])
        self.assertTrue(session and csrf and redirect)
