from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.admin_academic import router as admin_academic_router
from app.api.v1.admin_assessment import router as admin_assessment_router
from app.api.v1.admin_settings import router as admin_settings_router
from app.api.v1.ai_doubt import router as ai_doubt_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.engagement import router as engagement_router
from app.api.v1.student_academic import router as student_academic_router
from app.api.v1.student_assessment import router as student_assessment_router
from app.api.v1.teacher_academic import router as teacher_academic_router
from app.api.v1.teacher_assessment import router as teacher_assessment_router
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models import ParentProfile, StudentProfile, TeacherProfile, User
from app.schemas.auth import UserSessionOut
from app.schemas.dashboard import (
    AdminOverviewOut,
    HealthOut,
    ParentOverviewOut,
    StudentOverviewOut,
    TeacherOverviewOut,
)
from app.services.dashboard_service import (
    get_admin_overview,
    get_parent_overview,
    get_student_overview,
    get_teacher_overview,
)

api_router = APIRouter()


@api_router.get("/health", response_model=HealthOut, tags=["System"])
def health_check(settings: Settings = Depends(get_settings)) -> HealthOut:
    return HealthOut(status="ok", environment=settings.app_env, service=settings.app_name)


@api_router.get("/auth/me", response_model=UserSessionOut, tags=["Auth"])
def read_current_session(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserSessionOut:
    profile_id = None
    if current_user.role == "student":
        profile_id = db.scalar(select(StudentProfile.id).where(StudentProfile.user_id == current_user.id))
    elif current_user.role == "teacher":
        profile_id = db.scalar(select(TeacherProfile.id).where(TeacherProfile.user_id == current_user.id))
    elif current_user.role == "parent":
        profile_id = db.scalar(select(ParentProfile.id).where(ParentProfile.user_id == current_user.id))

    return UserSessionOut(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        phone=current_user.phone,
        role=current_user.role,  # type: ignore[arg-type]
        is_active=current_user.is_active,
        profile_id=profile_id,
    )


@api_router.get("/admin/overview", response_model=AdminOverviewOut, tags=["Admin"])
def read_admin_overview(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> AdminOverviewOut:
    return get_admin_overview(db)


@api_router.get("/teacher/overview", response_model=TeacherOverviewOut, tags=["Teacher"])
def read_teacher_overview(
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> TeacherOverviewOut:
    return get_teacher_overview(db, current_user)


@api_router.get("/student/overview", response_model=StudentOverviewOut, tags=["Student"])
def read_student_overview(
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> StudentOverviewOut:
    return get_student_overview(db, current_user)


@api_router.get("/parent/overview", response_model=ParentOverviewOut, tags=["Parent"])
def read_parent_overview(
    current_user: User = Depends(require_roles("parent")),
    db: Session = Depends(get_db),
) -> ParentOverviewOut:
    return get_parent_overview(db, current_user)


api_router.include_router(admin_academic_router)
api_router.include_router(admin_assessment_router)
api_router.include_router(admin_settings_router)
api_router.include_router(teacher_academic_router)
api_router.include_router(teacher_assessment_router)
api_router.include_router(student_academic_router)
api_router.include_router(student_assessment_router)
api_router.include_router(analytics_router)
api_router.include_router(engagement_router)
api_router.include_router(ai_doubt_router)
