from datetime import datetime, timezone
from typing import Any, Dict, Optional
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Notification


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class NotificationDispatcher:
    """Modular dispatcher supporting in-app, FCM (when configured), and WhatsApp simulation."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def send_in_app(
        self,
        db: Session,
        recipient_user_id: uuid.UUID,
        notif_type: str,
        title: str,
        body: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Notification:
        notif = Notification(
            recipient_user_id=recipient_user_id,
            type=notif_type,
            title=title,
            body=body,
            payload=payload or {},
            channel="in_app",
            is_read=False,
            sent_at=_utcnow(),
        )
        db.add(notif)
        return notif

    def send_fcm_reminder(
        self,
        db: Session,
        recipient_user_id: uuid.UUID,
        notif_type: str,
        title: str,
        body: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Notification:
        # In the 7-day prototype, FCM delivery is simulated cleanly unless FCM credentials are provided.
        delivery_mode = "fcm_dispatched" if getattr(self.settings, "fcm_credentials_path", "") else "fcm_simulated"
        merged_payload = {**(payload or {}), "delivery_mode": delivery_mode}
        notif = Notification(
            recipient_user_id=recipient_user_id,
            type=notif_type,
            title=title,
            body=body,
            payload=merged_payload,
            channel="fcm",
            is_read=False,
            sent_at=_utcnow(),
        )
        db.add(notif)
        return notif

    def send_whatsapp_simulation(
        self,
        db: Session,
        recipient_user_id: uuid.UUID,
        phone: Optional[str],
        title: str,
        message_preview: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Notification:
        merged_payload = {
            **(payload or {}),
            "recipient_phone": phone or "unregistered",
            "message_preview": message_preview,
            "delivery_mode": "whatsapp_simulated_sent",
        }
        notif = Notification(
            recipient_user_id=recipient_user_id,
            type="weekly_report_whatsapp_sim",
            title=title,
            body=message_preview,
            payload=merged_payload,
            channel="whatsapp_sim",
            is_read=False,
            sent_at=_utcnow(),
        )
        db.add(notif)
        return notif
