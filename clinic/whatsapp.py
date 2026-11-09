import hmac
import os
import requests
from django.utils import timezone

class WhatsAppConfigurationError(Exception):
    pass

def connection():
    base_url = os.environ.get("EVOLUTION_API_URL", "http://evolution:8080").rstrip("/")
    key = os.environ.get("EVOLUTION_API_KEY")
    instance = os.environ.get("EVOLUTION_INSTANCE", "oftalvista")
    if not key:
        raise WhatsAppConfigurationError("Falta configurar Evolution API.")
    response = requests.get(f"{base_url}/instance/connectionState/{instance}", headers={"apikey": key}, timeout=8)
    if response.status_code == 404:
        return "missing"
    response.raise_for_status()
    return response.json().get("instance", {}).get("state", "unknown")

def connect():
    base_url = os.environ.get("EVOLUTION_API_URL", "http://evolution:8080").rstrip("/")
    key = os.environ.get("EVOLUTION_API_KEY")
    instance = os.environ.get("EVOLUTION_INSTANCE", "oftalvista")
    if not key:
        raise WhatsAppConfigurationError("Falta configurar Evolution API.")
    headers = {"apikey": key}
    if connection() == "missing":
        response = requests.post(f"{base_url}/instance/create", headers=headers,
                                 json={"instanceName": instance, "qrcode": True, "integration": "WHATSAPP-BAILEYS"}, timeout=20)
        response.raise_for_status()
        data = response.json().get("qrcode") or {}
    else:
        response = requests.get(f"{base_url}/instance/connect/{instance}", headers=headers, timeout=20)
        response.raise_for_status()
        data = response.json()
    qr = data.get("base64", "")
    return qr if qr.startswith("data:image/png;base64,") and len(qr) < 200000 else ""

def send_reminder(appointment):
    base_url = os.environ.get("EVOLUTION_API_URL", "http://evolution:8080").rstrip("/")
    key = os.environ.get("EVOLUTION_API_KEY")
    instance = os.environ.get("EVOLUTION_INSTANCE", "oftalvista")
    if not key or not instance:
        raise WhatsAppConfigurationError("Falta configurar Evolution API.")
    appointment.patient.refresh_from_db(fields=["whatsapp_opt_in", "phone", "full_name"])
    if not appointment.patient.whatsapp_opt_in or not appointment.patient.phone:
        raise WhatsAppConfigurationError("El paciente no autorizó recordatorios o no tiene teléfono.")
    local_date = timezone.localtime(appointment.starts_at).strftime("%d/%m/%Y a las %H:%M")
    message = f"Hola {appointment.patient.full_name}. Te recordamos tu cita en el consultorio Oftalvista el {local_date}. Si necesitas cambiarla, comunícate con nosotros."
    response = requests.post(f"{base_url}/message/sendText/{instance}",
                             headers={"apikey": key},
                             json={"number": appointment.patient.phone.lstrip("+"), "text": message}, timeout=20)
    response.raise_for_status()
    data = response.json()
    message_id = data.get("key", {}).get("id", "")
    if not isinstance(message_id, str) or not message_id:
        raise ValueError("Evolution API no devolvió un identificador de mensaje.")
    return message_id

def send_text(phone, message):
    key = os.environ.get("EVOLUTION_API_KEY")
    if not key:
        raise WhatsAppConfigurationError("Falta configurar Evolution API.")
    base_url = os.environ.get("EVOLUTION_API_URL", "http://evolution:8080").rstrip("/")
    instance = os.environ.get("EVOLUTION_INSTANCE", "oftalvista")
    response = requests.post(f"{base_url}/message/sendText/{instance}", headers={"apikey": key},
                             json={"number": phone.lstrip("+"), "text": message}, timeout=20)
    response.raise_for_status()
    message_id = response.json().get("key", {}).get("id", "")
    if not isinstance(message_id, str) or not message_id:
        raise ValueError("Evolution API no devolvió un identificador de mensaje.")
    return message_id

def webhook_status():
    key = os.environ.get("EVOLUTION_API_KEY")
    if not key:
        raise WhatsAppConfigurationError("Falta configurar Evolution API.")
    base_url = os.environ.get("EVOLUTION_API_URL", "http://evolution:8080").rstrip("/")
    instance = os.environ.get("EVOLUTION_INSTANCE", "oftalvista")
    response = requests.get(f"{base_url}/webhook/find/{instance}", headers={"apikey": key}, timeout=8)
    if response.status_code == 404:
        return False
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        return False
    webhook = data.get("webhook", data)
    if isinstance(webhook, dict) and isinstance(webhook.get("webhook"), dict):
        webhook = webhook["webhook"]
    expected = os.environ.get("WHATSAPP_WEBHOOK_URL", "http://web:8000/whatsapp/webhook/")
    token = os.environ.get("WHATSAPP_WEBHOOK_TOKEN", "")
    headers = webhook.get("headers") or {}
    received = headers.get("X-Oftalvista-Webhook-Token", "") if isinstance(headers, dict) else ""
    return bool(webhook.get("enabled") and webhook.get("url") == expected
                and not webhook.get("webhookByEvents")
                and "MESSAGES_UPSERT" in webhook.get("events", [])
                and len(token) >= 32 and isinstance(received, str)
                and hmac.compare_digest(token, received))

def configure_webhook(enabled=True):
    key = os.environ.get("EVOLUTION_API_KEY")
    token = os.environ.get("WHATSAPP_WEBHOOK_TOKEN")
    if not key or not token or len(token) < 32:
        raise WhatsAppConfigurationError("Falta configurar el token privado del bot.")
    base_url = os.environ.get("EVOLUTION_API_URL", "http://evolution:8080").rstrip("/")
    instance = os.environ.get("EVOLUTION_INSTANCE", "oftalvista")
    url = os.environ.get("WHATSAPP_WEBHOOK_URL", "http://web:8000/whatsapp/webhook/")
    response = requests.post(f"{base_url}/webhook/set/{instance}", headers={"apikey": key},
                             json={"webhook": {"enabled": enabled, "url": url, "byEvents": False,
                                   "base64": False, "events": ["MESSAGES_UPSERT"],
                                   "headers": {"X-Oftalvista-Webhook-Token": token}}}, timeout=20)
    response.raise_for_status()
