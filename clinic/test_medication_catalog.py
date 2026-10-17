from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from .clinical_forms import medication_formset
from .models import Medication


class MedicationCatalogTests(TestCase):
    def test_import_preserves_missing_data_and_is_repeatable(self):
        call_command("import_clinic_medications", stdout=StringIO())
        count = Medication.objects.count()
        self.assertEqual(count, 30)
        call_command("import_clinic_medications", stdout=StringIO())
        self.assertEqual(Medication.objects.count(), count)
        vitamin = Medication.objects.get(brand="MACUVIT G")
        self.assertEqual(vitamin.generic_name, "")
        self.assertEqual(vitamin.composition, "")
        self.assertEqual(vitamin.quantity, "")
        self.assertEqual(vitamin.category, "VITAMINAS")
        compound = Medication.objects.get(composition="MITOMICINA 2 MG")
        self.assertEqual(compound.brand, "")
        self.assertEqual(compound.generic_name, "")
        self.assertEqual(compound.route, "")

    def test_brand_or_composition_identifies_a_prescription_without_generic(self):
        for identity in ({"brand": "Marca de prueba"}, {"composition": "Composición de prueba"}):
            data = {"medications-TOTAL_FORMS": "1", "medications-INITIAL_FORMS": "0",
                    "medications-0-dose": "Dosis de prueba", "medications-0-frequency": "Frecuencia de prueba",
                    "medications-0-duration": "Duración de prueba"}
            data.update({f"medications-0-{key}": value for key, value in identity.items()})
            formset = medication_formset(data)
            self.assertTrue(formset.is_valid(), formset.errors)
            self.assertEqual(formset.rows[0]["generic_name"], "")

    def test_dose_without_identification_is_rejected(self):
        formset = medication_formset({"medications-TOTAL_FORMS": "1", "medications-INITIAL_FORMS": "0",
                                     "medications-0-dose": "Dosis de prueba"})
        self.assertFalse(formset.is_valid())
        self.assertIn("generic_name", formset.errors[0])
