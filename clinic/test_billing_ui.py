from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django import forms
from .forms import RevenueEntryForm
from .models import RevenueEntry


class BillingPeriodTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser('billing_ui', password='test-only-not-a-real-secret')
        self.client.force_login(self.user)
        for day, amount in [(date(2026, 9, 1), 50), (date(2026, 11, 8), 100)]:
            RevenueEntry.objects.create(occurred_on=day, concept='Consulta ficticia', amount=amount, payment_method='cash', created_by=self.user)

    def test_month_year_and_clear_filter(self):
        url = reverse('revenue_entries')
        response = self.client.get(url, {'month_number':'11','year':'2026'})
        self.assertEqual(response.context['total'], 100)
        self.assertEqual(response.context['selected_number'], '11')
        self.assertEqual(self.client.get(url, {'month_number':'','year':'2026'}).context['total'], 150)
        self.assertEqual(self.client.get(url, {'month':'2026-09'}).context['total'], 50)
        self.assertEqual(self.client.get(url, {'month_number':'²','year':'2026'}).status_code, 200)

    def test_payment_buttons_preserve_submitted_choice_and_remove_side_note(self):
        self.assertIsInstance(RevenueEntryForm().fields['payment_method'].widget, forms.RadioSelect)
        response = self.client.post(reverse('revenue_entry_new'), {'occurred_on':'2026-11-08','concept':'Ficticio','amount':'-1','payment_method':'card'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form']['payment_method'].value(), 'card')
        self.assertNotContains(response, 'Sobre este registro')
