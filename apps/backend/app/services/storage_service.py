from pathlib import Path
import re
from typing import Optional
from urllib.parse import unquote
import uuid

import httpx
from fastapi import HTTPException, status

from app.core.config import Settings

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".png", ".jpg", ".jpeg"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
BUCKET_NAME = "learning-materials"
_SAFE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def validate_chapter_storage_path(
    chapter_id: uuid.UUID,
    storage_path: Optional[str],
) -> Optional[str]:
    """Validate that a material storage_path strictly belongs under `{chapter_id}/`."""
    if storage_path is None:
        return None
    if not isinstance(storage_path, str):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid storage_path format.",
        )
    if not storage_path or storage_path != storage_path.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="storage_path must be non-empty without surrounding whitespace.",
        )
    if "\\" in storage_path or "\x00" in storage_path or "://" in storage_path or "%" in storage_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed or encoded characters are not permitted in storage_path.",
        )
    if storage_path.startswith("/") or storage_path.endswith("/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="storage_path must not start or end with '/'.",
        )

    decoded = unquote(storage_path)
    if "\\" in decoded or "\x00" in decoded or "%" in decoded:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed or encoded characters are not permitted in storage_path.",
        )

    parts = decoded.split("/")
    if len(parts) < 2 or any(not p or p in (".", "..") for p in parts):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="storage_path must contain a valid '{chapter_id}/{filename}' path without traversal.",
        )
    if parts[0] != str(chapter_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="storage_path prefix must match the material's chapter_id.",
        )
    if any(not _SAFE_SEGMENT_RE.match(p) for p in parts[1:]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="storage_path contains invalid path characters.",
        )

    return storage_path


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
