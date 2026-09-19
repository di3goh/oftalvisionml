import csv
import random
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from clinic.importers import parse_row
from clinic.ml import features, train

class Command(BaseCommand):
    help = "Generate an isolated legacy model; never replaces modelo_inasistencia.joblib."

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--csv", type=str)
        group.add_argument("--demo", action="store_true")

    def handle(self, *args, **options):
        rows = []
        if options["demo"]:
            rng = random.Random(20260916)
            for _ in range(1200):
                weekday = rng.randrange(7)
                hour = rng.randrange(8, 19)
                lead = rng.randrange(1, 45)
                visits = rng.randrange(0, 12)
                missed = rng.randrange(0, min(visits, 3) + 1)
                starts = timezone.make_aware(datetime(2026, 1, 5, hour) + timedelta(days=weekday))
                booked = starts - timedelta(days=lead)
                risk = min(.85, .08 + .16 * missed + (.10 if visits == 0 else 0) + (.08 if lead < 3 else 0))
                rows.append((features(starts, booked, missed, visits), int(rng.random() < risk)))
            source = "demo_sintetico"
        else:
            historical = []
            try:
                with open(options["csv"], newline="", encoding="utf-8-sig") as file:
                    for number, row in enumerate(csv.DictReader(file), start=2):
                        _, starts, booked, missed, visits = parse_row(row)
                        outcome = str(row.get("resultado", "")).strip().lower()
                        if outcome not in ("asistio", "falto"):
                            raise ValueError(f"Fila {number}: resultado debe ser asistio o falto.")
                        historical.append((starts, features(starts, booked, missed, visits), int(outcome == "falto")))
            except (OSError, ValueError, KeyError) as exc:
                raise CommandError(str(exc)) from exc
            rows = [(values, outcome) for _, values, outcome in sorted(historical, key=lambda item: item[0])]
            source = "historico_real"
        try:
            metrics = train(rows, source=source, chronological=not options["demo"])
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"Legacy model trained in models/legacy: {metrics}"))
