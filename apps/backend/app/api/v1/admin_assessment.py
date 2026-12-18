import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models import User
from app.schemas.assessment import (
    AIQuestionGenerateIn,
    AIQuestionGenerateOut,
    QuestionCreate,
    QuestionSeedOut,
    QuestionStaffOut,
)
from app.services import assessment_service
from app.services.gemini_service import AIQuestionGenerator, get_question_gen_provider
from app.services.question_seed_service import seed_cbse_class10_questions

router = APIRouter(prefix="/admin", tags=["Admin Assessments & Question Bank"])
admin_guard = Depends(require_roles("admin"))


def get_question_gen_dep(settings: Settings = Depends(get_settings)) -> AIQuestionGenerator:
    return get_question_gen_provider(settings)


@router.get("/questions", response_model=List[QuestionStaffOut])
def list_questions(
    concept_id: Optional[uuid.UUID] = None,
    chapter_id: Optional[uuid.UUID] = None,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.list_questions_admin(db, concept_id=concept_id, chapter_id=chapter_id)


@router.post("/questions", response_model=QuestionStaffOut, status_code=status.HTTP_201_CREATED)
def create_question(payload: QuestionCreate, _: User = admin_guard, db: Session = Depends(get_db)):
    return assessment_service.create_question(db, payload)


@router.post("/questions/ai-generate", response_model=AIQuestionGenerateOut, status_code=status.HTTP_201_CREATED)
def generate_ai_questions(
    payload: AIQuestionGenerateIn,
    _: User = admin_guard,
    db: Session = Depends(get_db),
    generator: AIQuestionGenerator = Depends(get_question_gen_dep),
):
    return assessment_service.generate_ai_questions_admin(db, payload, generator)


@router.post("/syllabus/initialize-cbse-10-questions/{class_id}", response_model=QuestionSeedOut)
def seed_cbse_questions(class_id: uuid.UUID, _: User = admin_guard, db: Session = Depends(get_db)):
    return seed_cbse_class10_questions(db, class_id)
