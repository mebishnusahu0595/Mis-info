import logging
from typing import List, Dict
from app.core.config import settings

logger = logging.getLogger(__name__)

try:
    from twilio.rest import Client
    TWILIO_AVAILABLE = True
except Exception:
    TWILIO_AVAILABLE = False

def send_whatsapp_message(recipients: List[str], message: str) -> Dict:
    failures = []
    sent_count = 0
    if not (settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_WHATSAPP_FROM):
        logger.warning("Twilio credentials not configured. Skipping WhatsApp sends.")
        return {"sent_count": 0, "failures": recipients}

    if not TWILIO_AVAILABLE:
        logger.warning("Twilio library not installed.")
        return {"sent_count": 0, "failures": recipients}

    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    for recipient in recipients:
        try:
            msg = client.messages.create(
                body=message,
                from_=settings.TWILIO_WHATSAPP_FROM,
                to=recipient
            )
            sent_count += 1
        except Exception as exc:
            logger.exception("Failed to send WhatsApp to %s: %s", recipient, exc)
            failures.append(recipient)
    return {"sent_count": sent_count, "failures": failures}
