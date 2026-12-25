import secrets
import uuid
from typing import Any, Dict, Optional

import httpx
from fastapi import HTTPException, status

from app.core.config import Settings


def provision_supabase_auth_user(
    email: str,
    full_name: str,
    role: str,
    settings: Settings,
    explicit_auth_user_id: Optional[uuid.UUID] = None,
    password: Optional[str] = None,
) -> uuid.UUID:
    """Create a Supabase Auth user via Admin API when live Supabase is configured.

    Falls back to generating a local UUID when running in offline/SQLite test mode
    (when supabase_url or supabase_service_role_key are unset).
    """
    if explicit_auth_user_id is not None:
        return explicit_auth_user_id

    if not settings.supabase_url or not settings.supabase_service_role_key:
        return uuid.uuid4()

    endpoint = f"{settings.supabase_url.rstrip('/')}/auth/v1/admin/users"
    headers = {
        "apikey": settings.supabase_service_role_key,
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
        "Content-Type": "application/json",
    }
    initial_password = password if (password and len(password) >= 8) else secrets.token_urlsafe(18)
    payload = {
        "email": email.lower(),
        "password": initial_password,
        "email_confirm": True,
        "user_metadata": {"full_name": full_name, "role": role},
    }
    try:
        with httpx.Client(timeout=15.0) as client:
            res = client.post(endpoint, headers=headers, json=payload)
            if res.status_code in (200, 201):
                return uuid.UUID(res.json()["id"])
            # If user already exists in auth.users, look them up by email
            if res.status_code == 422:
                list_res = client.get(
                    f"{endpoint}?page=1&per_page=100",
                    headers=headers,
                )
                if list_res.status_code == 200:
                    for u in list_res.json().get("users", []):
                        if str(u.get("email", "")).lower() == email.lower():
                            return uuid.UUID(u["id"])
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Supabase Auth provisioning failed ({res.status_code}).",
            )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Network error provisioning Supabase Auth user.",
        ) from exc


def update_supabase_auth_user(
    auth_user_id: uuid.UUID,
    settings: Settings,
    full_name: Optional[str] = None,
    password: Optional[str] = None,
) -> None:
    """Update a user's password and/or full_name metadata via Supabase Auth Admin API.

    No-op in offline/SQLite test mode when supabase_url or service_role_key are unset.
    Passwords are never logged or returned.
    """
    if not full_name and not password:
        return
    if not settings.supabase_url or not settings.supabase_service_role_key:
        return

    endpoint = f"{settings.supabase_url.rstrip('/')}/auth/v1/admin/users/{auth_user_id}"
    headers = {
        "apikey": settings.supabase_service_role_key,
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
        "Content-Type": "application/json",
    }
    payload: Dict[str, Any] = {}
    if password:
        payload["password"] = password
    if full_name:
        payload["user_metadata"] = {"full_name": full_name}

    try:
        with httpx.Client(timeout=15.0) as client:
            res = client.put(endpoint, headers=headers, json=payload)
            if res.status_code not in (200, 201):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Supabase Auth user update failed ({res.status_code}).",
                )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Network error updating Supabase Auth user.",
        ) from exc


def delete_supabase_auth_user(
    auth_user_id: uuid.UUID,
    settings: Settings,
) -> None:
    """Delete a user from Supabase Auth via Admin API when live Supabase is configured.

    Ignores 404 (already removed). No-op in offline/SQLite test mode.
    """
    if not settings.supabase_url or not settings.supabase_service_role_key:
        return

    endpoint = f"{settings.supabase_url.rstrip('/')}/auth/v1/admin/users/{auth_user_id}"
    headers = {
        "apikey": settings.supabase_service_role_key,
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
    }
    try:
        with httpx.Client(timeout=15.0) as client:
            res = client.delete(endpoint, headers=headers)
            if res.status_code not in (200, 204, 404):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Supabase Auth user deletion failed ({res.status_code}).",
                )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Network error deleting Supabase Auth user.",
        ) from exc


def verify_supabase_password(
    email: str,
    password: str,
    settings: Settings,
) -> bool:
    """Verify an existing user's password via Supabase Auth password grant.

    Returns True only on valid credentials, False on invalid credentials.
    Passwords are never logged, persisted, or returned.
    """
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Live Supabase Auth verification is not configured on the backend.",
        )
    if not password:
        return False

    endpoint = f"{settings.supabase_url.rstrip('/')}/auth/v1/token?grant_type=password"
    headers = {
        "apikey": settings.supabase_anon_key,
        "Content-Type": "application/json",
    }
    try:
        with httpx.Client(timeout=15.0) as client:
            res = client.post(
                endpoint,
                headers=headers,
                json={"email": email.lower(), "password": password},
            )
            return res.status_code == 200
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to verify admin password with authentication server.",
        ) from exc


def send_gmail_otp_email(
    to_email: str,
    otp_code: str,
    settings: Settings,
    purpose: str = "Add New Admin Account",
) -> None:
    """Send a 6-digit OTP via Gmail SMTP using a Google App Password."""
    import smtplib
    from email.message import EmailMessage

    username = (settings.smtp_username or "").strip()
    app_password = (settings.smtp_app_password or "").replace(" ", "").strip()
    sender = (settings.smtp_from_email or username).strip()

    if not username or not app_password:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gmail OTP email is not configured on the backend (missing SMTP_USERNAME / SMTP_APP_PASSWORD).",
        )

    ttl_mins = max(1, int(settings.admin_otp_ttl_seconds // 60))
    msg = EmailMessage()
    msg["Subject"] = f"PERC Admin Security OTP: {purpose}"
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(
        f"Your PERC Admin verification code is:\n\n"
        f"    {otp_code}\n\n"
        f"Action: {purpose}\n"
        f"This code expires in {ttl_mins} minutes and can only be used once.\n\n"
        f"If you did not request this code, please change your admin password immediately."
    )

    try:
        with smtplib.SMTP(settings.smtp_host, int(settings.smtp_port), timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(username, app_password)
            server.send_message(msg)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to send OTP email via Gmail SMTP. Check SMTP credentials and App Password.",
        ) from exc
