import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models import User
from app.schemas.assessment import (
    PracticeAnswerIn,
    PracticeFeedbackOut,
    QuestionPublicOut,
    StudentTestSummaryOut,
    TestAttemptReviewOut,
    TestAttemptStartOut,
    TestSubmitIn,
)
from app.services import assessment_service

router = APIRouter(prefix="/student", tags=["Student Practice & Weekly Tests"])
student_guard = Depends(require_roles("student"))


@router.get("/practice/concepts/{concept_id}", response_model=List[QuestionPublicOut])
def get_practice_questions(
    concept_id: uuid.UUID,
    difficulty: Optional[str] = None,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.get_practice_questions(db, current_user, concept_id, difficulty)


@router.post("/practice/submit", response_model=PracticeFeedbackOut, status_code=status.HTTP_201_CREATED)
def submit_practice_answer(
    payload: PracticeAnswerIn,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return assessment_service.submit_practice_answer(db, current_user, payload, settings)


@router.get("/tests", response_model=List[StudentTestSummaryOut])
def list_student_tests(current_user: User = student_guard, db: Session = Depends(get_db)):
    return assessment_service.list_student_tests(db, current_user)


@router.post("/chapters/{chapter_id}/assessment/start", response_model=TestAttemptStartOut)
def start_chapter_assessment(
    chapter_id: uuid.UUID,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return assessment_service.start_chapter_assessment(db, current_user, chapter_id, settings)


@router.post("/tests/{test_id}/start", response_model=TestAttemptStartOut)
def start_weekly_test(
    test_id: uuid.UUID,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return assessment_service.start_weekly_test(db, current_user, test_id, settings)


@router.post("/tests/attempts/{attempt_id}/submit", response_model=TestAttemptReviewOut)
def submit_weekly_test(
    attempt_id: uuid.UUID,
    payload: TestSubmitIn,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return assessment_service.submit_weekly_test(db, current_user, attempt_id, payload, settings)


@router.get("/tests/attempts/{attempt_id}", response_model=TestAttemptReviewOut)
def get_attempt_review(
    attempt_id: uuid.UUID,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.get_student_attempt_review(db, current_user, attempt_id)
