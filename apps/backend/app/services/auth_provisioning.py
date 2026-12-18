import secrets
import uuid
from typing import Optional

import httpx
from fastapi import HTTPException, status

from app.core.config import Settings


def provision_supabase_auth_user(
    email: str,
    full_name: str,
    role: str,
    settings: Settings,
    explicit_auth_user_id: Optional[uuid.UUID] = None,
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
    temp_password = secrets.token_urlsafe(18)
    payload = {
        "email": email.lower(),
        "password": temp_password,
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
