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
    AdminTestCreate,
    QuestionCreate,
    QuestionSeedOut,
    QuestionSetBlueprintIn,
    QuestionSetDetailOut,
    QuestionStaffOut,
    QuestionUpdate,
    TestOut,
    TestStatusUpdate,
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
    include_archived: bool = False,
    archived_only: bool = False,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.list_questions_admin(
        db,
        concept_id=concept_id,
        chapter_id=chapter_id,
        include_archived=include_archived,
        archived_only=archived_only,
    )


@router.patch("/questions/{question_id}", response_model=QuestionStaffOut)
def update_question(
    question_id: uuid.UUID,
    payload: QuestionUpdate,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.update_question_admin(db, question_id, payload)


@router.post("/questions/{question_id}/archive", response_model=QuestionStaffOut)
def archive_question(
    question_id: uuid.UUID,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.set_question_active_admin(db, question_id, is_active=False)


@router.post("/questions/{question_id}/restore", response_model=QuestionStaffOut)
def restore_question(
    question_id: uuid.UUID,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.set_question_active_admin(db, question_id, is_active=True)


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


@router.get("/tests", response_model=List[TestOut])
def list_admin_tests(
    subject_id: Optional[uuid.UUID] = None,
    chapter_id: Optional[uuid.UUID] = None,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.list_tests_admin(db, subject_id=subject_id, chapter_id=chapter_id)


@router.get("/tests/{test_id}", response_model=QuestionSetDetailOut)
def get_admin_test_detail(
    test_id: uuid.UUID,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.get_test_detail_admin(db, test_id)


@router.post("/tests", response_model=TestOut, status_code=status.HTTP_201_CREATED)
def create_admin_test(
    payload: AdminTestCreate,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.create_test_admin(db, payload)


@router.post("/tests/auto-assemble", response_model=QuestionSetDetailOut, status_code=status.HTTP_201_CREATED)
def auto_assemble_admin_test(
    payload: QuestionSetBlueprintIn,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.auto_assemble_test_admin(db, payload)


@router.patch("/tests/{test_id}/status", response_model=TestOut)
def update_admin_test_status(
    test_id: uuid.UUID,
    payload: TestStatusUpdate,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.update_test_status_admin(db, test_id, payload)
