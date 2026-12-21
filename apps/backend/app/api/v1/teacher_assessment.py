import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models import User
from app.schemas.assessment import (
    QuestionCreate,
    QuestionSetBlueprintIn,
    QuestionSetDetailOut,
    QuestionStaffOut,
    SubjectiveEvaluationIn,
    TeacherAttemptSummaryOut,
    TestAttemptReviewOut,
    TestCreate,
    TestOut,
    TestStatusUpdate,
)
from app.services import assessment_service

router = APIRouter(prefix="/teacher", tags=["Teacher Assessments"])
teacher_guard = Depends(require_roles("teacher"))


@router.get("/questions", response_model=List[QuestionStaffOut])
def list_teacher_questions(
    subject_id: Optional[uuid.UUID] = None,
    concept_id: Optional[uuid.UUID] = None,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.list_questions_teacher(db, current_user, subject_id, concept_id)


@router.post("/questions", response_model=QuestionStaffOut, status_code=status.HTTP_201_CREATED)
def create_teacher_question(
    payload: QuestionCreate,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.create_question(db, payload, teacher_user=current_user)


@router.get("/tests", response_model=List[TestOut])
def list_teacher_tests(current_user: User = teacher_guard, db: Session = Depends(get_db)):
    return assessment_service.list_tests_teacher(db, current_user)


@router.post("/tests", response_model=TestOut, status_code=status.HTTP_201_CREATED)
def create_teacher_test(
    payload: TestCreate,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.create_test_teacher(db, current_user, payload)


@router.post("/tests/auto-assemble", response_model=QuestionSetDetailOut, status_code=status.HTTP_201_CREATED)
def auto_assemble_teacher_test(
    payload: QuestionSetBlueprintIn,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.auto_assemble_test_teacher(db, current_user, payload)


@router.get("/tests/{test_id}", response_model=QuestionSetDetailOut)
def get_teacher_test_detail(
    test_id: uuid.UUID,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.get_test_detail_teacher(db, current_user, test_id)


@router.patch("/tests/{test_id}/status", response_model=TestOut)
def update_teacher_test_status(
    test_id: uuid.UUID,
    payload: TestStatusUpdate,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.update_test_status_teacher(db, current_user, test_id, payload)


@router.get("/tests/{test_id}/attempts", response_model=List[TeacherAttemptSummaryOut])
def list_test_attempts(
    test_id: uuid.UUID,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.list_test_attempts_teacher(db, current_user, test_id)


@router.post("/attempts/{attempt_id}/evaluate", response_model=TestAttemptReviewOut)
def evaluate_subjective_attempt(
    attempt_id: uuid.UUID,
    payload: SubjectiveEvaluationIn,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return assessment_service.evaluate_subjective_attempt(db, current_user, attempt_id, payload, settings)
