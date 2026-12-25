from datetime import datetime, timedelta, timezone
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models import Assignment, Notification, StudentProfile, TeacherProfile, TeacherStudentMapping, Test, User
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


class AssignTestStudentsIn(BaseModel):
    student_ids: List[uuid.UUID] = Field(min_length=1)
    due_days: int = Field(default=7, ge=1, le=90)
    note: Optional[str] = Field(default=None, max_length=500)


@router.post("/tests/{test_id}/assign-students")
def assign_test_to_students(
    test_id: uuid.UUID,
    payload: AssignTestStudentsIn,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    tp = db.scalar(select(TeacherProfile).where(TeacherProfile.user_id == current_user.id))
    if tp is None:
        raise HTTPException(status_code=403, detail="Teacher profile not linked.")
    test = db.get(Test, test_id)
    if test is None:
        raise HTTPException(status_code=404, detail="Question paper set not found.")
    if test.teacher_id != tp.id:
        raise HTTPException(status_code=403, detail="You can only assign your own question paper sets.")

    due_at = datetime.now(timezone.utc) + timedelta(days=payload.due_days)
    assigned_count = 0
    for sid in set(payload.student_ids):
        mapping = db.scalar(
            select(TeacherStudentMapping).where(
                TeacherStudentMapping.teacher_id == tp.id,
                TeacherStudentMapping.student_id == sid,
                TeacherStudentMapping.subject_id == test.subject_id,
                TeacherStudentMapping.is_active.is_(True),
            )
        )
        if mapping is None:
            raise HTTPException(
                status_code=403,
                detail="One or more selected students are not assigned to you for this subject.",
            )
        student = db.get(StudentProfile, sid)
        if student is None:
            continue

        if test.chapter_id is not None:
            db.add(
                Assignment(
                    teacher_id=tp.id,
                    student_id=student.id,
                    class_id=student.class_id,
                    chapter_id=test.chapter_id,
                    title=f"Assigned Paper: {test.title}",
                    description=payload.note or f"Complete question paper set '{test.title}'.",
                    due_at=due_at,
                    status="assigned",
                )
            )

        note_suffix = f" Note: {payload.note.strip()}" if payload.note and payload.note.strip() else ""
        db.add(
            Notification(
                recipient_user_id=student.user_id,
                type="exam_reminder",
                title=f"New Question Paper: {test.title}",
                body=(
                    f"Your teacher assigned '{test.title}' ({test.duration_minutes} mins, "
                    f"{float(test.total_marks)} marks).{note_suffix}"
                ),
                payload={"test_id": str(test.id), "subject_id": str(test.subject_id)},
            )
        )
        assigned_count += 1

    db.commit()
    return {"test_id": str(test.id), "assigned_count": assigned_count}


@router.get("/tests/{test_id}/attempts", response_model=List[TeacherAttemptSummaryOut])
def list_test_attempts(
    test_id: uuid.UUID,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.list_test_attempts_teacher(db, current_user, test_id)


@router.get("/attempts/pending-grading", response_model=List[TeacherAttemptSummaryOut])
def list_pending_grading_attempts(
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.list_pending_grading_attempts_teacher(db, current_user)


@router.post("/attempts/{attempt_id}/evaluate", response_model=TestAttemptReviewOut)
def evaluate_subjective_attempt(
    attempt_id: uuid.UUID,
    payload: SubjectiveEvaluationIn,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return assessment_service.evaluate_subjective_attempt(db, current_user, attempt_id, payload, settings)
