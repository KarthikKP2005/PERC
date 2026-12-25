from datetime import date, timedelta
from typing import List, Optional
import uuid

from fastapi import APIRouter, Body, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.service import get_student_progress
from app.utils.pdf_report import build_weekly_report_pdf_bytes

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
    TeacherReminderIn,
    TopicDoubtAnswerIn,
    TopicDoubtCreateIn,
    TopicDoubtMessageCreateIn,
    TopicDoubtOut,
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


class WeeklyReportGenerateIn(BaseModel):
    teacher_feedback: Optional[str] = Field(default=None, max_length=2000)
    concepts_taught: Optional[List[str]] = None


@router.post("/teacher/reports/generate/{student_id}", response_model=WeeklyReportOut)
def generate_report_for_assigned_student(
    student_id: uuid.UUID,
    payload: Optional[WeeklyReportGenerateIn] = Body(default=None),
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
    summary = dict(r.summary_json or {})
    if payload is not None:
        if payload.teacher_feedback and payload.teacher_feedback.strip():
            summary["teacher_weekly_feedback"] = payload.teacher_feedback.strip()
        if payload.concepts_taught is not None:
            summary["concepts_taught_this_week"] = payload.concepts_taught
        r.summary_json = summary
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


@router.post("/teacher/reports/pdf/{student_id}")
def download_weekly_report_pdf(
    student_id: uuid.UUID,
    payload: Optional[WeeklyReportGenerateIn] = Body(default=None),
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    tp = engagement_service._require_teacher(db, current_user)
    engagement_service._verify_teacher_assigned_student(db, tp.id, student_id)
    today = date.today()
    week_start = today - timedelta(days=6)
    try:
        r = generate_weekly_report_for_student(db, student_id, week_start, today, settings)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    summary = dict(r.summary_json or {})
    taught = (
        payload.concepts_taught
        if (payload and payload.concepts_taught is not None)
        else summary.get("concepts_taught_this_week", [])
    )
    feedback = (
        payload.teacher_feedback.strip()
        if (payload and payload.teacher_feedback and payload.teacher_feedback.strip())
        else (
            summary.get("teacher_weekly_feedback")
            or "\n".join(summary.get("teacher_feedback_notes", [])[:2])
        )
    )
    progress = get_student_progress(db, student_id, settings)
    if feedback:
        summary["teacher_weekly_feedback"] = feedback
    if taught:
        summary["concepts_taught_this_week"] = taught
    r.summary_json = summary
    db.commit()

    pdf_bytes = build_weekly_report_pdf_bytes(
        student_name=summary.get("student_name", "Student"),
        week_start=str(week_start),
        week_end=str(today),
        attendance_pct=float(r.attendance_pct),
        overall_accuracy_pct=progress.overall_accuracy_pct,
        practice_accuracy_pct=float(r.practice_accuracy_pct),
        avg_test_score=float(r.avg_test_score),
        concepts_taught=list(taught),
        teacher_feedback=feedback,
        weak_concepts=list(summary.get("weak_concepts", [])),
        strong_concepts=list(summary.get("strong_concepts", [])),
    )
    safe_name = "".join(
        c if c.isalnum() or c in ("-", "_") else "_"
        for c in str(summary.get("student_name", "student"))
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="PERC_Weekly_Report_{safe_name}_{today}.pdf"'
        },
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


@router.post("/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_my_notification_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return engagement_service.mark_notification_read(db, current_user, notification_id)


@router.post("/teacher/reminders", response_model=NotificationOut, status_code=status.HTTP_201_CREATED)
def send_teacher_reminder(
    payload: TeacherReminderIn,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return engagement_service.send_teacher_reminder(db, current_user, payload, settings)


@router.post("/student/doubts", response_model=TopicDoubtOut, status_code=status.HTTP_201_CREATED)
def create_student_doubt(
    payload: TopicDoubtCreateIn,
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return engagement_service.create_student_doubt(db, current_user, payload, settings)


@router.get("/student/doubts", response_model=List[TopicDoubtOut])
def list_student_doubts(
    concept_id: Optional[uuid.UUID] = None,
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    return engagement_service.list_student_doubts(db, current_user, concept_id)


@router.get("/student/doubts/{doubt_id}", response_model=TopicDoubtOut)
def get_student_doubt_detail(
    doubt_id: uuid.UUID,
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    return engagement_service.get_student_doubt_detail(db, current_user, doubt_id)


@router.post("/student/doubts/{doubt_id}/messages", response_model=TopicDoubtOut)
def post_student_doubt_message(
    doubt_id: uuid.UUID,
    payload: TopicDoubtMessageCreateIn,
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return engagement_service.send_student_doubt_message(db, current_user, doubt_id, payload, settings)


@router.post("/student/doubts/{doubt_id}/read", response_model=TopicDoubtOut)
def mark_student_doubt_read(
    doubt_id: uuid.UUID,
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    return engagement_service.mark_student_doubt_read(db, current_user, doubt_id)


@router.get("/teacher/doubts", response_model=List[TopicDoubtOut])
def list_teacher_doubts(
    status_filter: Optional[str] = None,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
):
    return engagement_service.list_teacher_doubts(db, current_user, status_filter)


@router.get("/teacher/doubts/{doubt_id}", response_model=TopicDoubtOut)
def get_teacher_doubt_detail(
    doubt_id: uuid.UUID,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
):
    return engagement_service.get_teacher_doubt_detail(db, current_user, doubt_id)


@router.post("/teacher/doubts/{doubt_id}/answer", response_model=TopicDoubtOut)
def answer_teacher_doubt(
    doubt_id: uuid.UUID,
    payload: TopicDoubtAnswerIn,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return engagement_service.answer_teacher_doubt(db, current_user, doubt_id, payload, settings)


@router.post("/teacher/doubts/{doubt_id}/messages", response_model=TopicDoubtOut)
def post_teacher_doubt_message(
    doubt_id: uuid.UUID,
    payload: TopicDoubtMessageCreateIn,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return engagement_service.send_teacher_doubt_message(db, current_user, doubt_id, payload, settings)


@router.post("/teacher/doubts/{doubt_id}/resolve", response_model=TopicDoubtOut)
def resolve_teacher_doubt(
    doubt_id: uuid.UUID,
    current_user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return engagement_service.resolve_teacher_doubt(db, current_user, doubt_id, settings)


@router.get("/admin/doubts", response_model=List[TopicDoubtOut])
def list_admin_doubts(
    status_filter: Optional[str] = None,
    origin_type: Optional[str] = None,
    visibility: str = "all",
    student_q: Optional[str] = None,
    teacher_q: Optional[str] = None,
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return engagement_service.list_admin_doubts(
        db,
        status_filter=status_filter,
        origin_type=origin_type,
        visibility=visibility,
        student_q=student_q,
        teacher_q=teacher_q,
    )


@router.get("/admin/doubts/{doubt_id}", response_model=TopicDoubtOut)
def read_admin_doubt_detail(
    doubt_id: uuid.UUID,
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return engagement_service.get_admin_doubt_detail(db, doubt_id)
