"""Administrative no-show prediction using the clinic's vetted local artifact."""
import json
import unicodedata
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from django.conf import settings
from django.utils import timezone
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


MODEL_DIR = Path(settings.BASE_DIR) / "models"
MODEL_PATH = MODEL_DIR / "modelo_inasistencia_random_forest.joblib"
LEGACY_DIR = MODEL_DIR / "legacy"
LEGACY_MODEL_PATH = LEGACY_DIR / "attendance.joblib"
LEGACY_META_PATH = LEGACY_DIR / "attendance.json"
MODEL_SOURCE = "modelo_inasistencia"
MODEL_FEATURES = [
    "edad", "distrito", "zona_lima", "sexo_registrado", "paciente_nuevo",
    "citas_previas", "inasistencias_previas", "dias_anticipacion",
    "dia_semana", "canal_reserva",
]
LEGACY_FEATURES = ["weekday", "hour", "lead_days", "prior_no_shows", "prior_visits"]
WEEKDAYS = ["Lunes", "Martes", "Miercoles", "Jueves", "Viernes", "Sabado", "Domingo"]

DISTRICT_ZONES = {
    "Ancon": "Norte", "Carabayllo": "Norte", "Comas": "Norte", "Independencia": "Norte",
    "Los Olivos": "Norte", "Puente Piedra": "Norte", "San Martin De Porres": "Norte",
    "Brena": "Centro", "Jesus Maria": "Centro", "La Victoria": "Centro", "Lima Cercado": "Centro",
    "Lince": "Centro", "Rimac": "Centro", "Miraflores": "Centro", "Pueblo Libre": "Centro",
    "San Isidro": "Centro", "Santiago De Surco": "Centro",
    "Ate": "Este", "Chaclacayo": "Este", "Cieneguilla": "Este", "El Agustino": "Este",
    "La Molina": "Este", "Lurigancho-Chosica": "Este", "San Juan De Lurigancho": "Este",
    "San Luis": "Este", "Santa Anita": "Este",
}


def _without_accents(value):
    normalized = unicodedata.normalize("NFKD", str(value or "").strip())
    return "".join(character for character in normalized if not unicodedata.combining(character))


def normalize_district(value):
    candidate = " ".join(part.capitalize() for part in _without_accents(value).split())
    aliases = {"Lima": "Lima Cercado", "Cercado De Lima": "Lima Cercado",
               "Lurigancho Chosica": "Lurigancho-Chosica"}
    return aliases.get(candidate, candidate)


def appointment_features(appointment):
    patient = appointment.patient
    previous = patient.appointments.exclude(pk=appointment.pk).filter(starts_at__lt=appointment.starts_at, created_at__lt=appointment.created_at)
    anchor = patient.appointments.filter(imported_prior_appointments__isnull=False, starts_at__lte=appointment.starts_at).order_by('-starts_at', '-pk').first()
    baseline_total = anchor.imported_prior_appointments if anchor else 0
    baseline_missed = anchor.imported_prior_missed if anchor else 0
    if anchor:
        previous = previous.filter(starts_at__gte=anchor.starts_at)
    prior_total = baseline_total + previous.count()
    prior_missed = baseline_missed + previous.filter(status='missed').count()
    district = normalize_district(patient.district)
    local_start = timezone.localtime(appointment.starts_at) if timezone.is_aware(appointment.starts_at) else appointment.starts_at
    local_booked = timezone.localtime(appointment.booked_at) if timezone.is_aware(appointment.booked_at) else appointment.booked_at
    values = {
        "edad": patient.age,
        "distrito": district,
        "zona_lima": DISTRICT_ZONES.get(district),
        "sexo_registrado": patient.registered_sex,
        "paciente_nuevo": int(prior_total == 0),
        "citas_previas": prior_total,
        "inasistencias_previas": prior_missed,
        "dias_anticipacion": max(0, (local_start.date() - local_booked.date()).days),
        "dia_semana": WEEKDAYS[local_start.weekday()],
        "canal_reserva": "Whatsapp" if appointment.booking_channel == "whatsapp" else "Presencial",
    }
    return values


def validate_features(values):
    missing = [column for column in MODEL_FEATURES if column not in values]
    if missing:
        raise ValueError("Faltan columnas para predecir: " + ", ".join(missing))
    prepared = {column: values[column] for column in MODEL_FEATURES}
    required_text = ("distrito", "zona_lima", "sexo_registrado", "dia_semana", "canal_reserva")
    if any(prepared[column] in (None, "") for column in required_text) or prepared["edad"] in (None, ""):
        raise ValueError("Faltan datos administrativos requeridos para calcular el riesgo.")
    try:
        for column in ("edad", "paciente_nuevo", "citas_previas", "inasistencias_previas", "dias_anticipacion"):
            prepared[column] = int(prepared[column])
    except (TypeError, ValueError) as exc:
        raise ValueError("Las variables numéricas del modelo deben ser números enteros.") from exc
    if prepared["edad"] < 0 or prepared["citas_previas"] < 0 or prepared["inasistencias_previas"] < 0 or prepared["dias_anticipacion"] < 0:
        raise ValueError("Las variables numéricas del modelo no pueden ser negativas.")
    if prepared["paciente_nuevo"] not in (0, 1):
        raise ValueError("paciente_nuevo debe ser 0 o 1.")
    if prepared["inasistencias_previas"] > prepared["citas_previas"]:
        raise ValueError("Las inasistencias previas no pueden superar las citas previas.")
    return prepared


def _no_show_class_index(model):
    classes = list(model.classes_)
    for value in (1, "inasistencia"):
        if value in classes:
            return classes.index(value)
    raise ValueError("El modelo no contiene la clase objetivo de inasistencia.")


def predict(values):
    if not MODEL_PATH.exists():
        return None
    prepared = validate_features(values)
    frame = pd.DataFrame([[prepared[column] for column in MODEL_FEATURES]], columns=MODEL_FEATURES)
    try:
        model = joblib.load(MODEL_PATH)
        actual_features = list(getattr(model, "feature_names_in_", []))
        if actual_features and actual_features != MODEL_FEATURES:
            raise ValueError("Las columnas del modelo no coinciden con la integración configurada.")
        probabilities = model.predict_proba(frame)
        probability = float(probabilities[0][_no_show_class_index(model)])
    except (AttributeError, IndexError, TypeError, ValueError) as exc:
        raise ValueError("El modelo de inasistencia no pudo procesar estos datos administrativos.") from exc
    probability = min(1.0, max(0.0, probability))
    level = "Alto" if probability >= .60 else "Medio" if probability >= .30 else "Bajo"
    signals = []
    if prepared["inasistencias_previas"]:
        signals.append(f"{prepared['inasistencias_previas']} inasistencia(s) previa(s)")
    if prepared["paciente_nuevo"]:
        signals.append("paciente nuevo")
    if prepared["dias_anticipacion"] < 2:
        signals.append("reserva con poca anticipación")
    return {"probability": probability, "level": level,
            "probabilidad_inasistencia": probability, "nivel_riesgo": level.lower(),
            "signals": signals or ["sin señales administrativas destacadas"], "source": MODEL_SOURCE}


def appointment_prediction(appointment):
    try:
        return predict(appointment_features(appointment))
    except (OSError, ValueError):
        return None


def model_info():
    if not MODEL_PATH.exists():
        return None
    return {"source": MODEL_SOURCE, "model_type": "Random Forest", "features": MODEL_FEATURES,
            "artifact": MODEL_PATH.name, "status": "activo",
            "metrics": {"f1": "0,662 ± 0,140", "auc_roc": "0,850 ± 0,152",
                        "precision": "0,656 ± 0,178", "recall": "0,680 ± 0,110"}}


# Legacy training helpers remain isolated so old commands cannot replace the principal model.
def features(starts_at, booked_at, prior_no_shows, prior_visits):
    if timezone.is_aware(starts_at):
        starts_at = timezone.localtime(starts_at)
    if timezone.is_aware(booked_at):
        booked_at = timezone.localtime(booked_at)
    lead = max(0, min(365, (starts_at - booked_at).total_seconds() / 86400))
    return [starts_at.weekday(), starts_at.hour, lead, min(int(prior_no_shows), 50), min(int(prior_visits), 100)]


def train(rows, *, source, chronological=False):
    if len(rows) < 50:
        raise ValueError("Se necesitan al menos 50 citas históricas con resultado conocido.")
    x = np.array([row[0] for row in rows], dtype=float)
    y = np.array([row[1] for row in rows], dtype=int)
    if set(y) != {0, 1} or min(np.bincount(y)) < 10:
        raise ValueError("Se necesitan al menos 10 citas de cada resultado.")
    if chronological:
        split = int(len(rows) * .75)
        x_train, x_test, y_train, y_test = x[:split], x[split:], y[:split], y[split:]
    else:
        x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=.25, random_state=42, stratify=y)
    if set(y_train) != {0, 1} or set(y_test) != {0, 1}:
        raise ValueError("Los períodos de entrenamiento y prueba necesitan ambos resultados.")
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=42))
    model.fit(x_train, y_train)
    probabilities = model.predict_proba(x_test)[:, 1]
    metrics = {"source": source, "sample_count": len(rows), "roc_auc": round(float(roc_auc_score(y_test, probabilities)), 4),
               "brier_score": round(float(brier_score_loss(y_test, probabilities)), 4), "features": LEGACY_FEATURES,
               "trained_at": timezone.now().isoformat(), "status": "legacy_no_principal"}
    LEGACY_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, LEGACY_MODEL_PATH)
    LEGACY_META_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics
