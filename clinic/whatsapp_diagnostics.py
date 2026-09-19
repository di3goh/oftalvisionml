"""Privacy-preserving diagnostics for incoming Evolution API events."""
from django.core.signing import salted_hmac
from django.db import DatabaseError

from .models import WhatsAppEventLog


WRAPPER_TYPES = (
    "ephemeralMessage",
    "viewOnceMessage",
    "documentWithCaptionMessage",
    "viewOnceMessageV2",
    "viewOnceMessageV2Extension",
    "editedMessage",
    "associatedChildMessage",
    "groupStatusMessage",
    "groupStatusMessageV2",
)


def extract_text_content(content):
    """Return supported text and a safe content label without retaining the payload."""
    if not isinstance(content, dict):
        return None, "desconocido"

    normalized = content
    for _ in range(5):
        inner = None
        for wrapper_type in WRAPPER_TYPES:
            wrapper = normalized.get(wrapper_type)
            if isinstance(wrapper, dict) and isinstance(wrapper.get("message"), dict):
                inner = wrapper["message"]
                break
        if inner is None:
            break
        normalized = inner

    direct = normalized.get("conversation")
    if isinstance(direct, str) and direct.strip():
        return direct, "texto"

    extended = normalized.get("extendedTextMessage")
    if isinstance(extended, dict) and isinstance(extended.get("text"), str) and extended["text"].strip():
        return extended["text"], "texto extendido"

    buttons = normalized.get("buttonsResponseMessage")
    if isinstance(buttons, dict):
        text = buttons.get("selectedDisplayText") or buttons.get("selectedButtonId")
        if isinstance(text, str) and text.strip():
            return text, "respuesta de botón"

    list_response = normalized.get("listResponseMessage")
    if isinstance(list_response, dict):
        selection = list_response.get("singleSelectReply")
        text = (selection.get("selectedRowId") if isinstance(selection, dict) else None) or list_response.get("title")
        if isinstance(text, str) and text.strip():
            return text, "respuesta de lista"

    template = normalized.get("templateButtonReplyMessage")
    if isinstance(template, dict):
        text = template.get("selectedDisplayText") or template.get("selectedId")
        if isinstance(text, str) and text.strip():
            return text, "respuesta de plantilla"

    known_types = {
        "imageMessage": "imagen", "videoMessage": "video", "audioMessage": "audio",
        "documentMessage": "documento", "stickerMessage": "sticker",
        "reactionMessage": "reacción", "pollUpdateMessage": "encuesta",
        "locationMessage": "ubicación", "contactMessage": "contacto",
        "protocolMessage": "evento de protocolo",
    }
    for key, label in known_types.items():
        if key in normalized:
            return None, label
    return None, "formato no reconocido"


def contact_hint(jid):
    if not isinstance(jid, str):
        return ""
    digits = jid.split("@", 1)[0]
    return f"***{digits[-4:]}" if digits.isdigit() and len(digits) >= 4 else ""


def message_fingerprint(message_id):
    if not isinstance(message_id, str) or not message_id:
        return ""
    return salted_hmac("clinic.whatsapp-event", message_id).hexdigest()


def record_whatsapp_event(*, level, code, summary, jid="", message_id="", error_type="", inbound=None):
    """Diagnostics must never make webhook processing fail or store message bodies."""
    try:
        return WhatsAppEventLog.objects.create(
            level=level,
            code=code,
            summary=summary[:220],
            contact_hint=contact_hint(jid),
            message_fingerprint=message_fingerprint(message_id),
            error_type=error_type[:80],
            inbound_message=inbound,
        )
    except DatabaseError:
        return None
