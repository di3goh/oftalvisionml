from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from .models import PrintJob


class PrintNotificationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('notification_test')
        self.url = reverse('print_notifications')

    def test_requires_authentication_and_print_permission(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_only_pending_and_failed_with_timestamp_and_destination(self):
        self.user.user_permissions.add(Permission.objects.get(codename='view_printjob'))
        self.client.force_login(self.user)
        for status in [PrintJob.PENDING, PrintJob.FAILED, PrintJob.PRINTED, PrintJob.CANCELLED, PrintJob.PRINTING]:
            PrintJob.objects.create(title='Documento ficticio', document='test.pdf', original_filename='test.pdf', target_floor=2, status=status, created_by=self.user)
        response = self.client.get(self.url)
        data = response.json()
        self.assertEqual(data['count'], 2)
        self.assertEqual(len(data['items']), 2)
        self.assertIn('no-store', response['Cache-Control'])
        for item in data['items']:
            self.assertEqual(item['floor'], 'Segundo piso')
            self.assertIn('created_at', item)
            self.assertIn('floor=2', item['url'])
            self.assertNotIn('document', item)
        self.assertEqual(self.client.post(self.url).status_code, 405)

    def test_recent_list_is_bounded_but_counter_is_complete(self):
        self.user.user_permissions.add(Permission.objects.get(codename='view_printjob'))
        self.client.force_login(self.user)
        for index in range(10):
            PrintJob.objects.create(title=f'Ficticio {index}', document='test.pdf', original_filename='test.pdf', target_floor=1)
        data = self.client.get(self.url).json()
        self.assertEqual(data['count'], 10)
        self.assertEqual(len(data['items']), 8)
        self.assertEqual(data['items'][0]['title'], 'Ficticio 9')
