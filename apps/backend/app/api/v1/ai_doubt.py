from typing import List
import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models import User
from app.schemas.ai_doubt import (
    AdminAIAnalyticsOut,
    AIDoubtEscalateIn,
    AIDoubtMessageCreateIn,
    AIDoubtSendMessageOut,
    AIDoubtSessionCreateIn,
    AIDoubtSessionDetailOut,
    AIDoubtSessionSummaryOut,
)
from app.schemas.engagement import TopicDoubtOut
from app.services import ai_doubt_service
from app.services.gemini_service import AIDoubtProvider, get_ai_doubt_provider

router = APIRouter(tags=["AI Doubt Session"])
student_guard = Depends(require_roles("student"))
admin_guard = Depends(require_roles("admin"))


def get_doubt_provider_dep(settings: Settings = Depends(get_settings)) -> AIDoubtProvider:
    return get_ai_doubt_provider(settings)


@router.post(
    "/student/ai-doubt/sessions",
    response_model=AIDoubtSessionDetailOut,
    status_code=status.HTTP_201_CREATED,
)
def create_ai_doubt_session(
    payload: AIDoubtSessionCreateIn,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
):
    return ai_doubt_service.create_ai_session(db, current_user, payload)


@router.get("/student/ai-doubt/sessions", response_model=List[AIDoubtSessionSummaryOut])
def list_ai_doubt_sessions(
    current_user: User = student_guard,
    db: Session = Depends(get_db),
):
    return ai_doubt_service.list_ai_sessions(db, current_user)


@router.get(
    "/student/ai-doubt/sessions/{session_id}",
    response_model=AIDoubtSessionDetailOut,
)
def get_ai_doubt_session(
    session_id: uuid.UUID,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
):
    return ai_doubt_service.get_ai_session_detail(db, current_user, session_id)


@router.post(
    "/student/ai-doubt/sessions/{session_id}/messages",
    response_model=AIDoubtSendMessageOut,
)
def send_ai_doubt_message(
    session_id: uuid.UUID,
    payload: AIDoubtMessageCreateIn,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    provider: AIDoubtProvider = Depends(get_doubt_provider_dep),
):
    return ai_doubt_service.send_ai_doubt_message(db, current_user, session_id, payload, settings, provider)


@router.delete(
    "/student/ai-doubt/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_ai_doubt_session(
    session_id: uuid.UUID,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
):
    ai_doubt_service.delete_ai_session(db, current_user, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/student/ai-doubt/sessions/{session_id}/escalate",
    response_model=TopicDoubtOut,
    status_code=status.HTTP_201_CREATED,
)
def escalate_ai_doubt_to_teacher(
    session_id: uuid.UUID,
    payload: AIDoubtEscalateIn,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return ai_doubt_service.escalate_session_to_teacher(db, current_user, session_id, payload, settings)


@router.get("/admin/ai-doubt/analytics", response_model=AdminAIAnalyticsOut)
def read_admin_ai_doubt_analytics(
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return ai_doubt_service.get_admin_ai_analytics(db)
