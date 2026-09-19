import csv
import io
from datetime import datetime
import pdfplumber
from django.utils import timezone
from openpyxl import load_workbook

MAX_ROWS = 200
REQUIRED = {"nombre", "fecha_cita", "fecha_reserva", "faltas_previas", "visitas_previas"}
MODEL_REQUIRED = {"edad", "distrito", "zona_lima", "sexo_registrado", "paciente_nuevo", "citas_previas",
                  "inasistencias_previas", "dias_anticipacion", "dia_semana", "canal_reserva"}

def read_rows(upload, required=None):
    name = upload.name.lower()
    if name.endswith(".csv"):
        content = upload.read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(content))
        rows = list(reader)
    elif name.endswith(".xlsx"):
        book = load_workbook(upload, read_only=True, data_only=True)
        sheet = book.active
        iterator = sheet.iter_rows(values_only=True)
        headers = [str(v or "").strip().lower() for v in next(iterator, [])]
        rows = [dict(zip(headers, values)) for values in iterator]
        book.close()
    else:
        rows = []
        with pdfplumber.open(upload) as pdf:
            if len(pdf.pages) > 10:
                raise ValueError("El PDF debe tener como máximo 10 páginas.")
            for page in pdf.pages:
                for table in page.extract_tables() or []:
                    if not table:
                        continue
                    headers = [str(v or "").strip().lower() for v in table[0]]
                    rows.extend(dict(zip(headers, values)) for values in table[1:])
    if not rows:
        raise ValueError("No se encontraron filas de datos. Los PDF escaneados necesitan OCR previo.")
    if len(rows) > MAX_ROWS:
        raise ValueError(f"Máximo {MAX_ROWS} filas por archivo.")
    missing = (required or REQUIRED) - set(rows[0])
    if missing:
        raise ValueError("Faltan columnas: " + ", ".join(sorted(missing)))
    return rows


def parse_model_row(row):
    from .ml import MODEL_FEATURES, validate_features
    values = {column: row.get(column) for column in MODEL_FEATURES}
    return validate_features(values)

def parse_date(value):
    if isinstance(value, datetime):
        result = value
    else:
        raw = str(value or "").strip()
        result = None
        for fmt in ("%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%d", "%d/%m/%Y"):
            try:
                result = datetime.strptime(raw, fmt)
                break
            except ValueError:
                pass
        if result is None:
            raise ValueError(f"Fecha inválida: {raw[:35]}")
    return timezone.make_aware(result, timezone.get_current_timezone()) if timezone.is_naive(result) else result

def parse_row(row):
    name = str(row.get("nombre") or "").strip()
    if not name:
        raise ValueError("Falta el nombre.")
    starts = parse_date(row.get("fecha_cita"))
    booked = parse_date(row.get("fecha_reserva"))
    if booked > starts:
        raise ValueError("La reserva no puede ser posterior a la cita.")
    try:
        missed = int(row.get("faltas_previas") or 0)
        visits = int(row.get("visitas_previas") or 0)
    except (TypeError, ValueError):
        raise ValueError("El historial debe contener números enteros.")
    if missed < 0 or visits < 0 or missed > visits:
        raise ValueError("El historial de visitas e inasistencias es inconsistente.")
    return name, starts, booked, missed, visits
