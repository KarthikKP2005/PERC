from pathlib import Path
from typing import Optional
import uuid

import httpx
from fastapi import HTTPException, status

from app.core.config import Settings

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".png", ".jpg", ".jpeg"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
BUCKET_NAME = "learning-materials"


def create_signed_material_url(
    storage_path: Optional[str],
    settings: Settings,
    expires_in_seconds: int = 3600,
) -> Optional[str]:
    """Request a short-lived signed URL from Supabase Storage for private materials."""
    if not storage_path:
        return None
    if not settings.supabase_url or not settings.supabase_service_role_key:
        return None

    clean_path = storage_path.lstrip("/")
    endpoint = f"{settings.supabase_url.rstrip('/')}/storage/v1/object/sign/{BUCKET_NAME}/{clean_path}"
    headers = {
        "apikey": settings.supabase_service_role_key,
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
        "Content-Type": "application/json",
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            res = client.post(endpoint, headers=headers, json={"expiresIn": expires_in_seconds})
            if res.status_code != 200:
                return None
            signed_path = res.json().get("signedURL")
            if not signed_path:
                return None
            if signed_path.startswith("http"):
                return signed_path
            return f"{settings.supabase_url.rstrip('/')}/storage/v1{signed_path}"
    except httpx.HTTPError:
        return None


def upload_material_bytes(
    chapter_id: uuid.UUID,
    filename: str,
    content_type: str,
    data: bytes,
    settings: Settings,
) -> str:
    """Upload a learning material file into the private Supabase Storage bucket."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}.",
        )
    if len(data) == 0 or len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size must be between 1 byte and 10 MB.",
        )
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Storage is not configured (missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY).",
        )

    object_path = f"{chapter_id}/{uuid.uuid4()}{ext}"
    endpoint = f"{settings.supabase_url.rstrip('/')}/storage/v1/object/{BUCKET_NAME}/{object_path}"
    headers = {
        "apikey": settings.supabase_service_role_key,
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
        "Content-Type": content_type or "application/octet-stream",
    }
    try:
        with httpx.Client(timeout=20.0) as client:
            res = client.post(endpoint, headers=headers, content=data)
            if res.status_code not in (200, 201):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Failed to store file in Supabase Storage.",
                )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Network error while uploading file to Supabase Storage.",
        ) from exc

    return object_path
