from datetime import date, timedelta
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.automation.service import generate_weekly_report_for_student
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models import User
from app.schemas.engagement import (
    AttendanceBatchIn,
    AttendanceOut,
    CalendarEventIn,
    CalendarEventOut,
    InterventionOut,
    InterventionReviewIn,
    NotificationOut,
    ParentAttendanceSummaryOut,
    ParentChildDetailOut,
    TeacherAttemptDetailOut,
    TeacherFeedbackIn,
    TeacherFeedbackOut,
    WeeklyReportOut,
)
from app.services import engagement_service

router = APIRouter(tags=["Teacher, Parent & Automation Workflows"])


# ------------------------------------------------------------------------------
# Teacher Endpoints
# ------------------------------------------------------------------------------
@router.get("/teacher/attempts/{attempt_id}", response_model=TeacherAttemptDetailOut)
def read_teacher_attempt_detail(
    attempt_id: uuid.UUID,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
):
    return engagement_service.get_teacher_attempt_detail(db, current_user, attempt_id)


@router.post("/teacher/attendance", response_model=List[AttendanceOut], status_code=status.HTTP_201_CREATED)
def record_teacher_attendance(
    payload: AttendanceBatchIn,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return engagement_service.record_attendance_batch(db, current_user, payload, settings)


@router.get("/teacher/attendance/{student_id}", response_model=List[AttendanceOut])
def read_student_attendance_teacher(
    student_id: uuid.UUID,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
):
    return engagement_service.list_student_attendance_teacher(db, current_user, student_id)


@router.post("/teacher/feedback", response_model=TeacherFeedbackOut, status_code=status.HTTP_201_CREATED)
def post_teacher_feedback(
    payload: TeacherFeedbackIn,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return engagement_service.create_teacher_feedback(db, current_user, payload, settings)


@router.get("/teacher/interventions", response_model=List[InterventionOut])
def list_teacher_interventions(
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
):
    return engagement_service.list_teacher_interventions(db, current_user)


@router.post("/teacher/interventions/{intervention_id}/review", response_model=InterventionOut)
def review_teacher_intervention(
    intervention_id: uuid.UUID,
    payload: InterventionReviewIn,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return engagement_service.review_teacher_intervention(
        db, current_user, intervention_id, payload, settings
    )


@router.post("/teacher/reports/generate/{student_id}", response_model=WeeklyReportOut)
def generate_report_for_assigned_student(
    student_id: uuid.UUID,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    tp = engagement_service._require_teacher(db, current_user)
    engagement_service._verify_teacher_assigned_student(db, tp.id, student_id)
    today = date.today()
    try:
        r = generate_weekly_report_for_student(db, student_id, today - timedelta(days=6), today, settings)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    db.commit()
    return WeeklyReportOut(
        id=r.id,
        student_id=r.student_id,
        student_name=r.summary_json.get("student_name"),
        week_start=r.week_start,
        week_end=r.week_end,
        attendance_pct=float(r.attendance_pct),
        avg_test_score=float(r.avg_test_score),
        practice_accuracy_pct=float(r.practice_accuracy_pct),
        whatsapp_sim_status=r.whatsapp_sim_status,
        summary_json=r.summary_json,
        generated_at=r.generated_at,
    )


# ------------------------------------------------------------------------------
# Parent Endpoints (Strictly Child-Scoped)
# ------------------------------------------------------------------------------
@router.get("/parent/children/{student_id}/progress", response_model=ParentChildDetailOut)
def read_parent_child_progress(
    student_id: uuid.UUID,
    current_user: User = Depends(require_roles("parent")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return engagement_service.get_parent_child_detail(db, current_user, student_id, settings)


@router.get("/parent/children/{student_id}/attendance", response_model=ParentAttendanceSummaryOut)
def read_parent_child_attendance(
    student_id: uuid.UUID,
    current_user: User = Depends(require_roles("parent")),
    db: Session = Depends(get_db),
):
    return engagement_service.get_parent_child_attendance(db, current_user, student_id)


@router.get("/parent/children/{student_id}/reports", response_model=List[WeeklyReportOut])
def read_parent_child_reports(
    student_id: uuid.UUID,
    current_user: User = Depends(require_roles("parent")),
    db: Session = Depends(get_db),
):
    return engagement_service.list_parent_child_reports(db, current_user, student_id)


# ------------------------------------------------------------------------------
# Admin Calendar, Weekly Reports & Reminders + Shared Notifications
# ------------------------------------------------------------------------------
@router.get("/admin/calendar", response_model=List[CalendarEventOut])
def list_calendar_events(
    class_id: Optional[uuid.UUID] = None,
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return engagement_service.list_calendar_events(db, class_id)


@router.post("/admin/calendar", response_model=CalendarEventOut, status_code=status.HTTP_201_CREATED)
def create_calendar_event(
    payload: CalendarEventIn,
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return engagement_service.create_calendar_event(db, payload)


@router.post("/admin/reports/generate-weekly", response_model=List[WeeklyReportOut])
def generate_all_weekly_reports(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return engagement_service.generate_weekly_reports_all(db, settings)


@router.get("/admin/reports", response_model=List[WeeklyReportOut])
def list_all_reports(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return engagement_service.list_all_weekly_reports(db)


@router.post("/admin/automation/exam-reminders")
def run_exam_reminders(
    days_ahead: int = 7,
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    sent = engagement_service.trigger_exam_reminders(db, settings, days_ahead=days_ahead)
    return {"reminders_dispatched": sent}


@router.get("/notifications", response_model=List[NotificationOut])
def read_my_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return engagement_service.list_my_notifications(db, current_user)
