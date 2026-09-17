"""Attendance prediction from administrative scheduling history only."""
import json
from pathlib import Path
import joblib
import numpy as np
from django.conf import settings
from django.utils import timezone
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

MODEL_DIR = Path(settings.BASE_DIR) / "models"
MODEL_PATH = MODEL_DIR / "attendance.joblib"
META_PATH = MODEL_DIR / "attendance.json"
FEATURES = ["weekday", "hour", "lead_days", "prior_no_shows", "prior_visits"]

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
        raise ValueError("Se necesitan al menos 10 citas de cada resultado (asistió y faltó).")
    if chronological:
        split = int(len(rows) * .75)
        x_train, x_test, y_train, y_test = x[:split], x[split:], y[:split], y[split:]
        if set(y_train) != {0, 1} or set(y_test) != {0, 1}:
            raise ValueError("El período de entrenamiento y el de prueba necesitan ambos resultados.")
    else:
        x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.25, random_state=42, stratify=y)
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=42))
    model.fit(x_train, y_train)
    probabilities = model.predict_proba(x_test)[:, 1]
    metrics = {"source": source, "sample_count": len(rows), "holdout_count": len(y_test),
               "base_no_show_rate": round(float(y.mean()), 4),
               "brier_score": round(float(brier_score_loss(y_test, probabilities)), 4),
               "roc_auc": round(float(roc_auc_score(y_test, probabilities)), 4),
               "trained_at": timezone.now().isoformat(), "features": FEATURES,
               "validation": "latest_25_percent" if chronological else "stratified_random_25_percent"}
    MODEL_DIR.mkdir(exist_ok=True)
    temp_model = MODEL_DIR / "attendance.joblib.tmp"
    temp_meta = MODEL_DIR / "attendance.json.tmp"
    joblib.dump(model, temp_model)
    temp_meta.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    temp_model.replace(MODEL_PATH)
    temp_meta.replace(META_PATH)
    return metrics

def model_info():
    if not MODEL_PATH.exists() or not META_PATH.exists():
        return None
    return json.loads(META_PATH.read_text(encoding="utf-8"))

def predict(starts_at, booked_at, prior_no_shows, prior_visits):
    info = model_info()
    if not info:
        return None
    # Only load our own local artifact, never an uploaded pickle/joblib file.
    model = joblib.load(MODEL_PATH)
    values = features(starts_at, booked_at, prior_no_shows, prior_visits)
    probability = float(model.predict_proba([values])[0, 1])
    signals = []
    if prior_no_shows:
        signals.append(f"{prior_no_shows} inasistencia(s) previa(s)")
    if prior_visits == 0:
        signals.append("sin visitas previas registradas")
    if values[2] < 2:
        signals.append("reserva realizada con poca anticipación")
    if not signals:
        signals.append("sin señales administrativas destacadas")
    return {"probability": probability, "level": "Alto" if probability >= .6 else "Medio" if probability >= .3 else "Bajo",
            "signals": signals, "source": info["source"]}

def appointment_prediction(appointment):
    history = appointment.patient.appointments.filter(starts_at__lt=appointment.booked_at).exclude(pk=appointment.pk)
    no_shows = history.filter(status="missed").count()
    visits = history.filter(status__in=["attended", "missed"]).count()
    return predict(appointment.starts_at, appointment.booked_at, no_shows, visits)
