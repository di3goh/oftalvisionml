import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from clinic.models import Medication


class Command(BaseCommand):
    help = "Carga el catálogo del Word de Oftalvista conservando los datos ausentes."

    @transaction.atomic
    def handle(self, *args, **options):
        source = Path(__file__).resolve().parents[2] / "data" / "medications_oftalvista.json"
        rows = json.loads(source.read_text(encoding="utf-8"))
        created = 0
        for row in rows:
            if not any(row.get(key) for key in ("generic_name", "brand", "composition")):
                raise CommandError("Una fila no permite identificar el medicamento.")
            category = row.pop("category", "")
            candidate = Medication(**row, category=category)
            candidate.clean_fields()
            _, new = Medication.objects.get_or_create(**row, defaults={"category": category})
            created += new
        self.stdout.write(self.style.SUCCESS(f"Catálogo: {created} nuevos, {len(rows) - created} existentes. Campos ausentes conservados vacíos."))
