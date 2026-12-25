import hashlib
import hmac
import secrets
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models import (
    LearningMaterial,
    Notification,
    TopicDoubt,
    TopicDoubtMessage,
    User,
)
from app.services.auth_provisioning import (
    delete_supabase_auth_user,
    provision_supabase_auth_user,
    send_gmail_otp_email,
    verify_supabase_password,
)

router = APIRouter(prefix="/admin", tags=["Admin Settings & Security"])

# Process-local short-lived OTP store (stores HMAC-SHA256 hashes only, never plaintext OTPs)
# Keyed by (acting_admin_id, action_scope, optional_target_id) so OTPs cannot be cross-replayed.
_OtpKey = Tuple[uuid.UUID, str, Optional[str]]
_OTP_LOCK = threading.Lock()
_OTP_SERVER_SECRET = secrets.token_bytes(32)
_OTP_MAX_ATTEMPTS = 5
_OTP_RESEND_COOLDOWN_SECONDS = 60


@dataclass
class _PendingOtp:
    otp_digest: str
    expires_at: float
    attempts: int
    last_sent_at: float
    in_flight: bool = False


_PENDING_ADMIN_OTPS: Dict[_OtpKey, _PendingOtp] = {}


def _hash_otp(otp_key: _OtpKey, otp_code: str) -> str:
    msg = f"{otp_key[0]}:{otp_key[1]}:{otp_key[2] or ''}:{otp_code.strip()}".encode("utf-8")
    return hmac.new(_OTP_SERVER_SECRET, msg, hashlib.sha256).hexdigest()


def _issue_otp(
    otp_key: _OtpKey,
    to_email: str,
    purpose: str,
    settings: Settings,
) -> "AdminOtpRequestOut":
    now = time.time()
    # Reserve cooldown slot atomically before SMTP network I/O to prevent concurrent duplicate sends
    with _OTP_LOCK:
        prev = _PENDING_ADMIN_OTPS.get(otp_key)
        if prev and prev.in_flight:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="An OTP request is already in progress. Please wait a moment.",
            )
        if prev and (now - prev.last_sent_at) < _OTP_RESEND_COOLDOWN_SECONDS:
            wait_sec = int(_OTP_RESEND_COOLDOWN_SECONDS - (now - prev.last_sent_at)) + 1
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {wait_sec}s before requesting another OTP.",
            )
        placeholder = _PendingOtp(
            otp_digest="",
            expires_at=0.0,
            attempts=_OTP_MAX_ATTEMPTS,
            last_sent_at=now,
            in_flight=True,
        )
        _PENDING_ADMIN_OTPS[otp_key] = placeholder

    otp_code = f"{secrets.randbelow(1_000_000):06d}"
    ttl = max(120, int(settings.admin_otp_ttl_seconds))

    try:
        send_gmail_otp_email(
            to_email=to_email,
            otp_code=otp_code,
            settings=settings,
            purpose=purpose,
        )
    except Exception:
        with _OTP_LOCK:
            if prev is not None:
                _PENDING_ADMIN_OTPS[otp_key] = prev
            else:
                _PENDING_ADMIN_OTPS.pop(otp_key, None)
        raise

    with _OTP_LOCK:
        _PENDING_ADMIN_OTPS[otp_key] = _PendingOtp(
            otp_digest=_hash_otp(otp_key, otp_code),
            expires_at=time.time() + ttl,
            attempts=0,
            last_sent_at=now,
            in_flight=False,
        )

    return AdminOtpRequestOut(
        sent=True,
        sent_to_masked=_mask_email(to_email) or "your email",
        expires_in_seconds=ttl,
    )


def _consume_otp(otp_key: _OtpKey, otp_code: str) -> None:
    now = time.time()
    with _OTP_LOCK:
        pending = _PENDING_ADMIN_OTPS.get(otp_key)
        if pending is None or pending.in_flight:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No active OTP found for this action. Please request an OTP first.",
            )
        if now > pending.expires_at:
            _PENDING_ADMIN_OTPS.pop(otp_key, None)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="OTP has expired. Please request a new OTP.",
            )
        if pending.attempts >= _OTP_MAX_ATTEMPTS:
            _PENDING_ADMIN_OTPS.pop(otp_key, None)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many incorrect OTP attempts. Please request a new OTP.",
            )

        expected = pending.otp_digest
        actual = _hash_otp(otp_key, otp_code)
        if not hmac.compare_digest(expected, actual):
            pending.attempts += 1
            remaining = max(0, _OTP_MAX_ATTEMPTS - pending.attempts)
            if remaining == 0:
                _PENDING_ADMIN_OTPS.pop(otp_key, None)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid OTP code. {remaining} attempt(s) remaining.",
            )

        # Single-use: consume OTP immediately on successful verification
        _PENDING_ADMIN_OTPS.pop(otp_key, None)


def _validate_deletable_admin(
    db: Session,
    current_user: User,
    target_admin_id: uuid.UUID,
) -> User:
    if target_admin_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own currently logged-in admin account.",
        )
    target = db.get(User, target_admin_id)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Admin account not found.",
        )
    if target.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Specified user is not an admin account.",
        )
    active_admin_count = db.scalar(
        select(func.count()).select_from(User).where(User.role == "admin", User.is_active.is_(True))
    ) or 0
    if target.is_active and active_admin_count <= 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete the last remaining active admin account.",
        )
    return target


def _mask_email(email: str) -> Optional[str]:
    cleaned = (email or "").strip()
    if "@" not in cleaned:
        return None
    local, domain = cleaned.split("@", 1)
    if len(local) <= 2:
        masked_local = local[0] + "*" * max(1, len(local) - 1)
    else:
        masked_local = local[:2] + "*" * min(5, len(local) - 2)
    return f"{masked_local}@{domain}"


class AdminAccountOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    is_active: bool
    created_at: datetime


class AdminSettingsStatusOut(BaseModel):
    student_ai_configured: bool
    student_ai_fallback_configured: bool
    student_ai_key_count: int = 0
    admin_qgen_configured: bool
    admin_qgen_fallback_configured: bool
    admin_qgen_key_count: int = 0
    teacher_ai_configured: bool
    gmail_otp_configured: bool
    gmail_sender_masked: Optional[str] = None
    gemini_model: str


class AdminOtpRequestIn(BaseModel):
    current_admin_password: str = Field(min_length=1, max_length=128)


class AdminOtpRequestOut(BaseModel):
    sent: bool
    sent_to_masked: str
    expires_in_seconds: int


class CreateAdminAccountIn(BaseModel):
    current_admin_password: str = Field(min_length=1, max_length=128)
    otp_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    full_name: str = Field(min_length=2, max_length=255)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class DeleteAdminAccountIn(BaseModel):
    current_admin_password: str = Field(min_length=1, max_length=128)
    otp_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class DeleteAdminAccountOut(BaseModel):
    deleted: bool
    admin_id: uuid.UUID
    email: str


@router.get("/settings/status", response_model=AdminSettingsStatusOut)
def get_admin_settings_status(
    _: User = Depends(require_roles("admin")),
    settings: Settings = Depends(get_settings),
) -> AdminSettingsStatusOut:
    """Return non-secret boolean readiness flags for backend-managed integrations."""
    smtp_user = (settings.smtp_username or "").strip()
    smtp_pass = (settings.smtp_app_password or "").strip()
    student_keys = settings.student_gemini_keys()
    admin_keys = settings.admin_qgen_gemini_keys()
    return AdminSettingsStatusOut(
        student_ai_configured=bool(student_keys),
        student_ai_fallback_configured=len(student_keys) > 1,
        student_ai_key_count=len(student_keys),
        admin_qgen_configured=bool(admin_keys),
        admin_qgen_fallback_configured=len(admin_keys) > 1,
        admin_qgen_key_count=len(admin_keys),
        teacher_ai_configured=bool((settings.gemini_teacher_api_key or "").strip()),
        gmail_otp_configured=bool(smtp_user and smtp_pass),
        gmail_sender_masked=_mask_email(settings.smtp_from_email or smtp_user)
        if smtp_user
        else None,
        gemini_model=settings.gemini_model,
    )


@router.get("/admins", response_model=List[AdminAccountOut])
def list_admin_accounts(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> List[AdminAccountOut]:
    admins = list(
        db.scalars(
            select(User).where(User.role == "admin").order_by(User.created_at.asc())
        ).all()
    )
    return [
        AdminAccountOut(
            id=u.id,
            email=u.email,
            full_name=u.full_name,
            is_active=u.is_active,
            created_at=u.created_at,
        )
        for u in admins
    ]


@router.post("/admins/request-otp", response_model=AdminOtpRequestOut)
def request_add_admin_otp(
    payload: AdminOtpRequestIn,
    current_user: User = Depends(require_roles("admin")),
    settings: Settings = Depends(get_settings),
) -> AdminOtpRequestOut:
    """Verify current admin's password and email a 6-digit OTP to add a new admin."""
    if not verify_supabase_password(current_user.email, payload.current_admin_password, settings):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current admin password is incorrect.",
        )

    return _issue_otp(
        otp_key=(current_user.id, "add_admin", None),
        to_email=current_user.email,
        purpose="Add New Admin Account",
        settings=settings,
    )


@router.post("/admins", response_model=AdminAccountOut, status_code=status.HTTP_201_CREATED)
def create_admin_account(
    payload: CreateAdminAccountIn,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AdminAccountOut:
    """Create a new admin account after verifying current admin password AND Gmail OTP."""
    if not verify_supabase_password(current_user.email, payload.current_admin_password, settings):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current admin password is incorrect.",
        )

    _consume_otp((current_user.id, "add_admin", None), payload.otp_code)

    normalized_email = payload.email.strip().lower()
    cleaned_name = payload.full_name.strip()
    if "@" not in normalized_email:
        raise HTTPException(status_code=400, detail="Enter a valid email address for the new admin.")
    if len(cleaned_name) < 2:
        raise HTTPException(status_code=400, detail="New admin full name must be at least 2 characters.")

    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    auth_user_id = provision_supabase_auth_user(
        email=normalized_email,
        full_name=cleaned_name,
        role="admin",
        settings=settings,
        password=payload.password,
    )
    new_admin = User(
        id=auth_user_id,
        email=normalized_email,
        full_name=cleaned_name,
        role="admin",
        is_active=True,
    )
    db.add(new_admin)
    db.commit()
    db.refresh(new_admin)

    return AdminAccountOut(
        id=new_admin.id,
        email=new_admin.email,
        full_name=new_admin.full_name,
        is_active=new_admin.is_active,
        created_at=new_admin.created_at,
    )


@router.post("/admins/{admin_id}/request-delete-otp", response_model=AdminOtpRequestOut)
def request_delete_admin_otp(
    admin_id: uuid.UUID,
    payload: AdminOtpRequestIn,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AdminOtpRequestOut:
    """Verify current admin password and email a target-scoped OTP to delete another admin."""
    target = _validate_deletable_admin(db, current_user, admin_id)
    if not verify_supabase_password(current_user.email, payload.current_admin_password, settings):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current admin password is incorrect.",
        )

    return _issue_otp(
        otp_key=(current_user.id, "delete_admin", str(target.id)),
        to_email=current_user.email,
        purpose=f"Delete Admin Account ({target.email})",
        settings=settings,
    )


@router.post("/admins/{admin_id}/delete", response_model=DeleteAdminAccountOut)
def delete_admin_account(
    admin_id: uuid.UUID,
    payload: DeleteAdminAccountIn,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DeleteAdminAccountOut:
    """Delete another admin account after verifying current admin password AND target-scoped Gmail OTP."""
    target = _validate_deletable_admin(db, current_user, admin_id)
    if not verify_supabase_password(current_user.email, payload.current_admin_password, settings):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current admin password is incorrect.",
        )

    _consume_otp((current_user.id, "delete_admin", str(target.id)), payload.otp_code)

    doubt_msg_count = db.scalar(
        select(func.count())
        .select_from(TopicDoubtMessage)
        .where(TopicDoubtMessage.sender_user_id == target.id)
    ) or 0
    if doubt_msg_count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This account owns historical doubt messages and cannot be deleted directly.",
        )

    target_email = target.email
    delete_supabase_auth_user(target.id, settings)

    # Reassign/clear foreign keys before deleting the admin user row
    db.execute(
        update(LearningMaterial)
        .where(LearningMaterial.uploaded_by == target.id)
        .values(uploaded_by=current_user.id)
    )
    db.execute(
        update(TopicDoubt)
        .where(TopicDoubt.resolved_by_user_id == target.id)
        .values(resolved_by_user_id=None)
    )
    db.execute(
        delete(Notification).where(Notification.recipient_user_id == target.id)
    )
    db.delete(target)
    db.commit()

    return DeleteAdminAccountOut(deleted=True, admin_id=admin_id, email=target_email)
