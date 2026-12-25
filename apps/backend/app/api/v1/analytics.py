import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics import service as analytics_service
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models import StudentProfile, User
from app.schemas.analytics import (
    AdminAnalyticsOverviewOut,
    RevisionScheduleItemOut,
    StudentProgressOut,
    TeacherStudentAnalyticsOut,
    WeakConceptsResponseOut,
)

router = APIRouter(tags=["Performance Analytics"])


def _student_id_for_user(db: Session, user: User) -> uuid.UUID:
    sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if sp is None:
        raise HTTPException(status_code=403, detail="Student profile not linked.")
    return sp.id


@router.get("/student/analytics/progress", response_model=StudentProgressOut)
def read_student_progress(
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    student_id = _student_id_for_user(db, current_user)
    return analytics_service.get_student_progress(db, student_id, settings)


@router.get("/student/analytics/weak-concepts", response_model=WeakConceptsResponseOut)
def read_student_weak_concepts(
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    student_id = _student_id_for_user(db, current_user)
    return analytics_service.get_student_weak_concepts(db, student_id, settings)


@router.post("/student/revisions/{revision_id}/complete", response_model=RevisionScheduleItemOut)
def complete_student_revision(
    revision_id: uuid.UUID,
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    return analytics_service.complete_revision(db, current_user, revision_id)


@router.get("/teacher/analytics/students/{student_id}", response_model=TeacherStudentAnalyticsOut)
def read_teacher_student_analytics(
    student_id: uuid.UUID,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return analytics_service.get_teacher_student_analytics(db, current_user, student_id, settings)


@router.get("/admin/analytics/overview", response_model=AdminAnalyticsOverviewOut)
def read_admin_analytics_overview(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return analytics_service.get_admin_analytics_overview(db, settings)


@router.get("/admin/analytics/students/{student_id}", response_model=TeacherStudentAnalyticsOut)
def read_admin_student_analytics(
    student_id: uuid.UUID,
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    progress = analytics_service.get_student_progress(db, student_id, settings)
    weak = analytics_service.get_student_weak_concepts(db, student_id, settings)
    return TeacherStudentAnalyticsOut(progress=progress, weak_concepts=weak)
