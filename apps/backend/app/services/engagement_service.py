from datetime import date, datetime, timedelta, timezone
from typing import List, Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.analytics.service import get_student_progress
from app.automation.notifications import NotificationDispatcher
from app.automation.service import (
    evaluate_teacher_interventions_for_student,
    generate_weekly_report_for_student,
    run_exam_reminders_job,
)
from app.core.config import Settings
from app.models import (
    AcademicCalendar,
    Assignment,
    Attendance,
    Chapter,
    Concept,
    Notification,
    ParentProfile,
    Question,
    SchoolClass,
    StudentAnswer,
    StudentParentMapping,
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    TeacherFeedback,
    TeacherIntervention,
    TeacherProfile,
    TeacherStudentMapping,
    Test,
    TestAttempt,
    TestQuestion,
    TopicDoubt,
    User,
    WeeklyReport,
)
from app.schemas.engagement import (
    AttendanceBatchIn,
    AttendanceOut,
    CalendarEventIn,
    InterventionOut,
    InterventionReviewIn,
    ParentAttendanceSummaryOut,
    ParentChildDetailOut,
    TeacherAttemptAnswerItemOut,
    TeacherAttemptDetailOut,
    TeacherFeedbackIn,
    TeacherFeedbackOut,
    TeacherReminderIn,
    TopicDoubtAnswerIn,
    TopicDoubtCreateIn,
    TopicDoubtOut,
    WeeklyReportOut,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _require_teacher(db: Session, user: User) -> TeacherProfile:
    tp = db.scalar(select(TeacherProfile).where(TeacherProfile.user_id == user.id))
    if tp is None:
        raise HTTPException(status_code=403, detail="Teacher profile not linked.")
    return tp


def _verify_teacher_assigned_student(db: Session, teacher_id: uuid.UUID, student_id: uuid.UUID) -> None:
    assigned = db.scalar(
        select(TeacherStudentMapping).where(
            TeacherStudentMapping.teacher_id == teacher_id,
            TeacherStudentMapping.student_id == student_id,
            TeacherStudentMapping.is_active.is_(True),
        )
    )
    if assigned is None:
        raise HTTPException(status_code=403, detail="Student is not assigned to you.")


def _require_parent_for_student(db: Session, user: User, student_id: uuid.UUID) -> ParentProfile:
    pp = db.scalar(select(ParentProfile).where(ParentProfile.user_id == user.id))
    if pp is None:
        raise HTTPException(status_code=403, detail="Parent profile not linked.")
    link = db.scalar(
        select(StudentParentMapping).where(
            StudentParentMapping.parent_id == pp.id,
            StudentParentMapping.student_id == student_id,
        )
    )
    if link is None:
        raise HTTPException(status_code=403, detail="You can only access your linked child's records.")
    return pp


# ------------------------------------------------------------------------------
# Teacher Attempt Inspection (for Subjective Grading)
# ------------------------------------------------------------------------------
def get_teacher_attempt_detail(
    db: Session, user: User, attempt_id: uuid.UUID
) -> TeacherAttemptDetailOut:
    tp = _require_teacher(db, user)
    attempt = db.get(TestAttempt, attempt_id)
    if attempt is None or attempt.test_id is None:
        raise HTTPException(status_code=404, detail="Test attempt not found.")
    test = db.get(Test, attempt.test_id)
    if test is None or test.teacher_id != tp.id:
        raise HTTPException(status_code=403, detail="You can only inspect attempts for your own tests.")

    student = db.get(StudentProfile, attempt.student_id)
    stu_user = db.get(User, student.user_id) if student else None
    tq_marks = {
        tq.question_id: float(tq.marks)
        for tq in db.scalars(select(TestQuestion).where(TestQuestion.test_id == test.id)).all()
    }
    rows = db.execute(
        select(StudentAnswer, Question)
        .join(Question, StudentAnswer.question_id == Question.id)
        .where(StudentAnswer.attempt_id == attempt.id)
        .order_by(StudentAnswer.answered_at.asc())
    ).all()

    return TeacherAttemptDetailOut(
        attempt_id=attempt.id,
        test_id=test.id,
        test_title=test.title,
        student_id=attempt.student_id,
        student_name=stu_user.full_name if stu_user else "Student",
        status=attempt.status,
        total_score=float(attempt.total_score),
        max_score=float(attempt.max_score),
        accuracy_pct=float(attempt.accuracy_pct),
        submitted_at=attempt.submitted_at,
        answers=[
            TeacherAttemptAnswerItemOut(
                question_id=q.id,
                prompt=q.prompt,
                question_type=q.question_type,
                max_marks=tq_marks.get(q.id, float(q.marks)),
                selected_option_id=ans.selected_option_id,
                answer_text=ans.answer_text,
                is_correct=ans.is_correct,
                marks_awarded=float(ans.marks_awarded),
                feedback_note=ans.feedback_note,
            )
            for ans, q in rows
        ],
    )


# ------------------------------------------------------------------------------
# Teacher Attendance, Feedback & Auditable Interventions
# ------------------------------------------------------------------------------
def record_attendance_batch(
    db: Session, user: User, payload: AttendanceBatchIn, settings: Settings
) -> List[Attendance]:
    tp = _require_teacher(db, user)
    saved: List[Attendance] = []
    touched_students: List[uuid.UUID] = []

    for rec in payload.records:
        _verify_teacher_assigned_student(db, tp.id, rec.student_id)
        existing = db.scalar(
            select(Attendance).where(
                Attendance.student_id == rec.student_id,
                Attendance.attendance_date == payload.attendance_date,
                Attendance.subject_id == payload.subject_id,
            )
        )
        if existing is None:
            existing = Attendance(
                student_id=rec.student_id,
                teacher_id=tp.id,
                subject_id=payload.subject_id,
                attendance_date=payload.attendance_date,
                status=rec.status,
                remarks=rec.remarks,
            )
            db.add(existing)
        else:
            existing.status = rec.status
            existing.remarks = rec.remarks
            existing.teacher_id = tp.id
        saved.append(existing)
        touched_students.append(rec.student_id)

    db.flush()
    for sid in set(touched_students):
        evaluate_teacher_interventions_for_student(db, sid, settings)
    db.commit()
    for obj in saved:
        db.refresh(obj)
    return saved


def list_student_attendance_teacher(
    db: Session, user: User, student_id: uuid.UUID
) -> List[Attendance]:
    tp = _require_teacher(db, user)
    _verify_teacher_assigned_student(db, tp.id, student_id)
    return list(
        db.scalars(
            select(Attendance)
            .where(Attendance.student_id == student_id)
            .order_by(Attendance.attendance_date.desc())
        ).all()
    )


def create_teacher_feedback(
    db: Session, user: User, payload: TeacherFeedbackIn, settings: Settings
) -> TeacherFeedbackOut:
    tp = _require_teacher(db, user)
    _verify_teacher_assigned_student(db, tp.id, payload.student_id)

    fb = TeacherFeedback(
        teacher_id=tp.id,
        student_id=payload.student_id,
        concept_id=payload.concept_id,
        test_attempt_id=payload.test_attempt_id,
        category=payload.category,
        feedback_text=payload.feedback_text.strip(),
        requires_parent_visibility=payload.requires_parent_visibility,
    )
    db.add(fb)
    db.flush()

    dispatcher = NotificationDispatcher(settings)
    student = db.get(StudentProfile, payload.student_id)
    if student:
        dispatcher.send_in_app(
            db,
            student.user_id,
            "teacher_feedback",
            f"Feedback from {user.full_name}",
            fb.feedback_text,
            {"feedback_id": str(fb.id)},
        )
    if payload.requires_parent_visibility:
        parent_users = list(
            db.scalars(
                select(User)
                .join(ParentProfile, ParentProfile.user_id == User.id)
                .join(StudentParentMapping, StudentParentMapping.parent_id == ParentProfile.id)
                .where(StudentParentMapping.student_id == payload.student_id)
            ).all()
        )
        for p_user in parent_users:
            dispatcher.send_in_app(
                db,
                p_user.id,
                "parent_teacher_feedback",
                f"Teacher Note from {user.full_name}",
                fb.feedback_text,
                {"feedback_id": str(fb.id), "student_id": str(payload.student_id)},
            )

    db.commit()
    db.refresh(fb)
    return TeacherFeedbackOut(
        id=fb.id,
        teacher_id=fb.teacher_id,
        teacher_name=user.full_name,
        student_id=fb.student_id,
        concept_id=fb.concept_id,
        category=fb.category,  # type: ignore[arg-type]
        feedback_text=fb.feedback_text,
        requires_parent_visibility=fb.requires_parent_visibility,
        created_at=fb.created_at,
    )


def list_teacher_interventions(db: Session, user: User) -> List[InterventionOut]:
    tp = _require_teacher(db, user)
    rows = db.execute(
        select(TeacherIntervention, User.full_name)
        .join(StudentProfile, TeacherIntervention.student_id == StudentProfile.id)
        .join(User, StudentProfile.user_id == User.id)
        .where(TeacherIntervention.teacher_id == tp.id)
        .order_by(TeacherIntervention.created_at.desc())
    ).all()
    return [
        InterventionOut(
            id=iv.id,
            teacher_id=iv.teacher_id,
            student_id=iv.student_id,
            student_name=s_name,
            trigger_reason=iv.trigger_reason,
            weak_concept_ids=[str(x) for x in (iv.weak_concept_ids or [])],
            recommended_action=iv.recommended_action,
            status=iv.status,
            approved_at=iv.approved_at,
            created_at=iv.created_at,
        )
        for iv, s_name in rows
    ]


def review_teacher_intervention(
    db: Session,
    user: User,
    intervention_id: uuid.UUID,
    payload: InterventionReviewIn,
    settings: Settings,
) -> InterventionOut:
    tp = _require_teacher(db, user)
    iv = db.get(TeacherIntervention, intervention_id)
    if iv is None:
        raise HTTPException(status_code=404, detail="Intervention not found.")
    if iv.teacher_id != tp.id:
        raise HTTPException(status_code=403, detail="Cannot review another teacher's intervention.")

    status_map = {"approve": "approved", "resolve": "resolved", "dismiss": "dismissed"}
    iv.status = status_map[payload.action]
    if payload.recommended_action:
        iv.recommended_action = payload.recommended_action.strip()
    if payload.action in ("approve", "resolve"):
        iv.approved_at = _utcnow()

    # Auditable feedback log when teacher approves or resolves an intervention
    if payload.action in ("approve", "resolve"):
        action_note = iv.recommended_action or f"Intervention {iv.status} by {user.full_name}."
        db.add(
            TeacherFeedback(
                teacher_id=tp.id,
                student_id=iv.student_id,
                category="intervention",
                feedback_text=f"[{iv.status.upper()}] {action_note} (Trigger: {iv.trigger_reason})",
                requires_parent_visibility=payload.notify_parent,
            )
        )
        dispatcher = NotificationDispatcher(settings)
        student = db.get(StudentProfile, iv.student_id)
        if student:
            dispatcher.send_in_app(
                db,
                student.user_id,
                "intervention_plan",
                "Academic Support Plan",
                action_note,
                {"intervention_id": str(iv.id)},
            )
        if payload.notify_parent:
            for p_user in db.scalars(
                select(User)
                .join(ParentProfile, ParentProfile.user_id == User.id)
                .join(StudentParentMapping, StudentParentMapping.parent_id == ParentProfile.id)
                .where(StudentParentMapping.student_id == iv.student_id)
            ).all():
                dispatcher.send_in_app(
                    db,
                    p_user.id,
                    "parent_intervention_update",
                    "Teacher Support Plan Approved",
                    action_note,
                    {"intervention_id": str(iv.id), "student_id": str(iv.student_id)},
                )

    db.commit()
    db.refresh(iv)
    stu_name = (
        db.scalar(
            select(User.full_name)
            .join(StudentProfile, StudentProfile.user_id == User.id)
            .where(StudentProfile.id == iv.student_id)
        )
        or "Student"
    )
    return InterventionOut(
        id=iv.id,
        teacher_id=iv.teacher_id,
        student_id=iv.student_id,
        student_name=stu_name,
        trigger_reason=iv.trigger_reason,
        weak_concept_ids=[str(x) for x in (iv.weak_concept_ids or [])],
        recommended_action=iv.recommended_action,
        status=iv.status,
        approved_at=iv.approved_at,
        created_at=iv.created_at,
    )


# ------------------------------------------------------------------------------
# Parent Child-Scoped Dashboards & Weekly Reports
# ------------------------------------------------------------------------------
def get_parent_child_detail(
    db: Session, user: User, student_id: uuid.UUID, settings: Settings
) -> ParentChildDetailOut:
    _require_parent_for_student(db, user, student_id)
    student = db.get(StudentProfile, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found.")

    progress = get_student_progress(db, student_id, settings)
    class_name = db.scalar(select(SchoolClass.name).where(SchoolClass.id == student.class_id)) if student.class_id else None

    att_rows = list(db.scalars(select(Attendance).where(Attendance.student_id == student_id)).all())
    att_pct = (
        round((sum(1 for a in att_rows if a.status in ("present", "late")) / len(att_rows)) * 100.0, 2)
        if att_rows
        else None
    )

    completed_chapters = sum(1 for ch in progress.chapter_progress if ch.teaching_completion_pct >= 100.0)
    strong_concepts = [c.concept_title for c in progress.concept_mastery if c.mastery_status == "strong"]
    weak_concepts = [
        c.concept_title
        for c in progress.concept_mastery
        if c.mastery_status in ("requires_attention", "needs_improvement")
    ]

    assignments = [
        {"id": str(a.id), "title": a.title, "status": a.status, "due_at": str(a.due_at)}
        for a in db.scalars(
            select(Assignment).where(
                Assignment.student_id == student_id,
                Assignment.status.in_(["assigned", "overdue"]),
            )
        ).all()
    ]

    fb_rows = db.execute(
        select(TeacherFeedback, User.full_name)
        .join(TeacherProfile, TeacherFeedback.teacher_id == TeacherProfile.id)
        .join(User, TeacherProfile.user_id == User.id)
        .where(
            TeacherFeedback.student_id == student_id,
            TeacherFeedback.requires_parent_visibility.is_(True),
        )
        .order_by(TeacherFeedback.created_at.desc())
        .limit(10)
    ).all()
    feedback_list = [
        TeacherFeedbackOut(
            id=fb.id,
            teacher_id=fb.teacher_id,
            teacher_name=t_name,
            student_id=fb.student_id,
            concept_id=fb.concept_id,
            category=fb.category,  # type: ignore[arg-type]
            feedback_text=fb.feedback_text,
            requires_parent_visibility=fb.requires_parent_visibility,
            created_at=fb.created_at,
        )
        for fb, t_name in fb_rows
    ]

    today = date.today()
    exams = (
        list(
            db.scalars(
                select(AcademicCalendar)
                .where(
                    AcademicCalendar.class_id == student.class_id,
                    AcademicCalendar.event_type == "exam",
                    AcademicCalendar.event_date >= today,
                )
                .order_by(AcademicCalendar.event_date.asc())
                .limit(5)
            ).all()
        )
        if student.class_id
        else []
    )

    return ParentChildDetailOut(
        student_id=student.id,
        student_name=progress.student_name,
        class_name=class_name,
        attendance_pct=att_pct,
        completed_chapters_count=completed_chapters,
        total_chapters_count=len(progress.chapter_progress),
        strong_concepts=strong_concepts,
        weak_concepts=weak_concepts,
        test_history=[t.model_dump() for t in progress.test_history],
        pending_assignments=assignments,
        teacher_feedback=feedback_list,
        upcoming_examinations=exams,
        subject_performance=progress.subject_performance,
        chapter_progress=progress.chapter_progress,
    )


def get_parent_child_attendance(
    db: Session, user: User, student_id: uuid.UUID
) -> ParentAttendanceSummaryOut:
    _require_parent_for_student(db, user, student_id)
    student = db.get(StudentProfile, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found.")
    stu_user = db.get(User, student.user_id)

    records = list(
        db.scalars(
            select(Attendance)
            .where(Attendance.student_id == student_id)
            .order_by(Attendance.attendance_date.desc())
        ).all()
    )
    total = len(records)
    present = sum(1 for r in records if r.status == "present")
    absent = sum(1 for r in records if r.status == "absent")
    late = sum(1 for r in records if r.status == "late")
    pct = round(((present + late) / total) * 100.0, 2) if total > 0 else None

    return ParentAttendanceSummaryOut(
        student_id=student.id,
        student_name=stu_user.full_name if stu_user else "Student",
        total_days=total,
        present_days=present,
        absent_days=absent,
        late_days=late,
        attendance_pct=pct,
        records=[AttendanceOut.model_validate(r) for r in records],
    )


def list_parent_child_reports(
    db: Session, user: User, student_id: uuid.UUID
) -> List[WeeklyReportOut]:
    _require_parent_for_student(db, user, student_id)
    reports = list(
        db.scalars(
            select(WeeklyReport)
            .where(WeeklyReport.student_id == student_id)
            .order_by(WeeklyReport.week_end.desc())
        ).all()
    )
    return [
        WeeklyReportOut(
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
        for r in reports
    ]


# ------------------------------------------------------------------------------
# Calendar, Reports & Notifications (Admin / Shared)
# ------------------------------------------------------------------------------
def list_calendar_events(db: Session, class_id: Optional[uuid.UUID] = None) -> List[AcademicCalendar]:
    stmt = select(AcademicCalendar).order_by(AcademicCalendar.event_date.asc())
    if class_id:
        stmt = stmt.where(AcademicCalendar.class_id == class_id)
    return list(db.scalars(stmt).all())


def create_calendar_event(db: Session, payload: CalendarEventIn) -> AcademicCalendar:
    ev = AcademicCalendar(**payload.model_dump())
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


def generate_weekly_reports_all(db: Session, settings: Settings) -> List[WeeklyReportOut]:
    today = date.today()
    week_start = today - timedelta(days=6)
    students = list(
        db.scalars(
            select(StudentProfile)
            .join(User, StudentProfile.user_id == User.id)
            .where(User.is_active.is_(True))
        ).all()
    )
    outs: List[WeeklyReportOut] = []
    for sp in students:
        r = generate_weekly_report_for_student(db, sp.id, week_start, today, settings)
        outs.append(
            WeeklyReportOut(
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
        )
    db.commit()
    return outs


def list_all_weekly_reports(db: Session) -> List[WeeklyReportOut]:
    reports = list(db.scalars(select(WeeklyReport).order_by(WeeklyReport.generated_at.desc())).all())
    return [
        WeeklyReportOut(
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
        for r in reports
    ]


def trigger_exam_reminders(db: Session, settings: Settings, days_ahead: int = 7) -> int:
    count = run_exam_reminders_job(db, settings, days_ahead=days_ahead)
    db.commit()
    return count


DOUBT_EXPIRY_HOURS = 3


def _prune_expired_doubts_and_notifications(db: Session) -> datetime:
    """Remove doubts 3 hours after being replied or marked read, and read notifications >3h."""
    cutoff = _utcnow() - timedelta(hours=DOUBT_EXPIRY_HOURS)
    deleted_doubts = db.execute(
        delete(TopicDoubt).where(
            or_(
                TopicDoubt.answered_at <= cutoff,
                TopicDoubt.student_read_at <= cutoff,
            )
        )
    )
    deleted_notifs = db.execute(
        delete(Notification).where(
            Notification.is_read.is_(True),
            Notification.updated_at <= cutoff,
        )
    )
    if (deleted_doubts.rowcount or 0) > 0 or (deleted_notifs.rowcount or 0) > 0:
        db.commit()
    return cutoff


def list_my_notifications(db: Session, user: User) -> List[Notification]:
    cutoff = _prune_expired_doubts_and_notifications(db)
    return list(
        db.scalars(
            select(Notification)
            .where(
                Notification.recipient_user_id == user.id,
                or_(
                    Notification.is_read.is_(False),
                    Notification.updated_at > cutoff,
                ),
            )
            .order_by(Notification.created_at.desc())
            .limit(30)
        ).all()
    )


def mark_notification_read(db: Session, user: User, notification_id: uuid.UUID) -> Notification:
    notif = db.get(Notification, notification_id)
    if notif is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    if notif.recipient_user_id != user.id:
        raise HTTPException(status_code=403, detail="Cannot update another user's notification.")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


def send_teacher_reminder(
    db: Session, user: User, payload: TeacherReminderIn, settings: Settings
) -> Notification:
    tp = _require_teacher(db, user)
    _verify_teacher_assigned_student(db, tp.id, payload.student_id)
    stu = db.get(StudentProfile, payload.student_id)
    if stu is None:
        raise HTTPException(status_code=404, detail="Student not found.")

    dispatcher = NotificationDispatcher(settings)
    meta = {"student_id": str(stu.id), "teacher_id": str(tp.id)}
    if payload.concept_id is not None:
        meta["concept_id"] = str(payload.concept_id)

    notif = dispatcher.send_fcm_reminder(
        db,
        stu.user_id,
        "teacher_reminder",
        payload.title.strip(),
        payload.message.strip(),
        meta,
    )
    if payload.notify_parent:
        parent_ids = list(
            db.scalars(
                select(StudentParentMapping.parent_id).where(StudentParentMapping.student_id == stu.id)
            ).all()
        )
        for pid in parent_ids:
            pp = db.get(ParentProfile, pid)
            if pp:
                dispatcher.send_fcm_reminder(
                    db,
                    pp.user_id,
                    "parent_reminder",
                    f"Reminder: {payload.title.strip()}",
                    payload.message.strip(),
                    meta,
                )
    db.commit()
    db.refresh(notif)
    return notif


# ------------------------------------------------------------------------------
# Topic Doubt Clearance (Student -> Teacher -> Admin)
# ------------------------------------------------------------------------------
def _serialize_doubts(db: Session, rows: List[TopicDoubt]) -> List[TopicDoubtOut]:
    if not rows:
        return []
    student_ids = {r.student_id for r in rows}
    subject_ids = {r.subject_id for r in rows}
    chapter_ids = {r.chapter_id for r in rows}
    concept_ids = {r.concept_id for r in rows}
    teacher_ids = {r.answered_by_teacher_id for r in rows if r.answered_by_teacher_id is not None}

    stu_names = dict(
        db.execute(
            select(StudentProfile.id, User.full_name)
            .join(User, StudentProfile.user_id == User.id)
            .where(StudentProfile.id.in_(student_ids))
        ).all()
    )
    subj_names = dict(db.execute(select(Subject.id, Subject.name).where(Subject.id.in_(subject_ids))).all())
    chap_names = dict(db.execute(select(Chapter.id, Chapter.title).where(Chapter.id.in_(chapter_ids))).all())
    con_names = dict(db.execute(select(Concept.id, Concept.title).where(Concept.id.in_(concept_ids))).all())
    tea_names = (
        dict(
            db.execute(
                select(TeacherProfile.id, User.full_name)
                .join(User, TeacherProfile.user_id == User.id)
                .where(TeacherProfile.id.in_(teacher_ids))
            ).all()
        )
        if teacher_ids
        else {}
    )

    return [
        TopicDoubtOut(
            id=r.id,
            student_id=r.student_id,
            student_name=stu_names.get(r.student_id, "Student"),
            subject_id=r.subject_id,
            subject_name=subj_names.get(r.subject_id, ""),
            chapter_id=r.chapter_id,
            chapter_title=chap_names.get(r.chapter_id, ""),
            concept_id=r.concept_id,
            concept_title=con_names.get(r.concept_id, ""),
            doubt_text=r.doubt_text,
            status=r.status,  # type: ignore[arg-type]
            teacher_answer=r.teacher_answer,
            answered_by_teacher_id=r.answered_by_teacher_id,
            answered_by_teacher_name=(
                tea_names.get(r.answered_by_teacher_id) if r.answered_by_teacher_id else None
            ),
            answered_at=r.answered_at,
            student_read_at=r.student_read_at,
            created_at=r.created_at,
        )
        for r in rows
    ]


def create_student_doubt(
    db: Session, user: User, payload: TopicDoubtCreateIn, settings: Settings
) -> TopicDoubtOut:
    student = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if student is None:
        raise HTTPException(status_code=403, detail="Student profile not linked.")

    concept = db.get(Concept, payload.concept_id)
    if concept is None or not concept.is_active:
        raise HTTPException(status_code=404, detail="Concept not found.")
    chapter = db.get(Chapter, concept.chapter_id)
    if chapter is None or not chapter.is_active or not chapter.is_published:
        raise HTTPException(status_code=404, detail="Chapter is not published.")

    enrolled = db.scalar(
        select(StudentSubjectMapping.id).where(
            StudentSubjectMapping.student_id == student.id,
            StudentSubjectMapping.subject_id == chapter.subject_id,
            StudentSubjectMapping.is_active.is_(True),
        )
    )
    if enrolled is None:
        raise HTTPException(status_code=403, detail="You are not enrolled in this subject.")

    doubt = TopicDoubt(
        student_id=student.id,
        subject_id=chapter.subject_id,
        chapter_id=chapter.id,
        concept_id=concept.id,
        doubt_text=payload.doubt_text.strip(),
        status="open",
    )
    db.add(doubt)
    db.flush()

    teacher_user_ids = list(
        db.scalars(
            select(TeacherProfile.user_id)
            .join(TeacherStudentMapping, TeacherStudentMapping.teacher_id == TeacherProfile.id)
            .where(
                TeacherStudentMapping.student_id == student.id,
                TeacherStudentMapping.subject_id == chapter.subject_id,
                TeacherStudentMapping.is_active.is_(True),
            )
        ).all()
    )
    dispatcher = NotificationDispatcher(settings)
    for t_uid in set(teacher_user_ids):
        dispatcher.send_in_app(
            db,
            t_uid,
            "new_topic_doubt",
            f"New Doubt on {concept.title}",
            f"{user.full_name}: {doubt.doubt_text}",
            {"doubt_id": str(doubt.id), "concept_id": str(concept.id), "student_id": str(student.id)},
        )

    db.commit()
    db.refresh(doubt)
    return _serialize_doubts(db, [doubt])[0]


def list_student_doubts(
    db: Session, user: User, concept_id: Optional[uuid.UUID] = None
) -> List[TopicDoubtOut]:
    student = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if student is None:
        raise HTTPException(status_code=403, detail="Student profile not linked.")
    cutoff = _prune_expired_doubts_and_notifications(db)
    stmt = select(TopicDoubt).where(
        TopicDoubt.student_id == student.id,
        or_(TopicDoubt.answered_at.is_(None), TopicDoubt.answered_at > cutoff),
        or_(TopicDoubt.student_read_at.is_(None), TopicDoubt.student_read_at > cutoff),
    )
    if concept_id is not None:
        stmt = stmt.where(TopicDoubt.concept_id == concept_id)
    rows = list(db.scalars(stmt.order_by(TopicDoubt.created_at.desc()).limit(50)).all())
    return _serialize_doubts(db, rows)


def mark_student_doubt_read(
    db: Session, user: User, doubt_id: uuid.UUID
) -> TopicDoubtOut:
    student = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if student is None:
        raise HTTPException(status_code=403, detail="Student profile not linked.")
    doubt = db.get(TopicDoubt, doubt_id)
    if doubt is None:
        raise HTTPException(status_code=404, detail="Doubt not found.")
    if doubt.student_id != student.id:
        raise HTTPException(status_code=403, detail="Cannot update another student's doubt.")
    if doubt.student_read_at is None:
        doubt.student_read_at = _utcnow()
        db.commit()
        db.refresh(doubt)
    return _serialize_doubts(db, [doubt])[0]


def list_teacher_doubts(
    db: Session, user: User, status_filter: Optional[str] = None
) -> List[TopicDoubtOut]:
    tp = _require_teacher(db, user)
    assigned_students = set(
        db.scalars(
            select(TeacherStudentMapping.student_id).where(
                TeacherStudentMapping.teacher_id == tp.id,
                TeacherStudentMapping.is_active.is_(True),
            )
        ).all()
    )
    if not assigned_students:
        return []
    cutoff = _prune_expired_doubts_and_notifications(db)
    stmt = select(TopicDoubt).where(
        TopicDoubt.student_id.in_(assigned_students),
        or_(TopicDoubt.answered_at.is_(None), TopicDoubt.answered_at > cutoff),
        or_(TopicDoubt.student_read_at.is_(None), TopicDoubt.student_read_at > cutoff),
    )
    if status_filter in ("open", "answered"):
        stmt = stmt.where(TopicDoubt.status == status_filter)
    rows = list(db.scalars(stmt.order_by(TopicDoubt.status.desc(), TopicDoubt.created_at.desc()).limit(60)).all())
    return _serialize_doubts(db, rows)


def answer_teacher_doubt(
    db: Session,
    user: User,
    doubt_id: uuid.UUID,
    payload: TopicDoubtAnswerIn,
    settings: Settings,
) -> TopicDoubtOut:
    tp = _require_teacher(db, user)
    doubt = db.get(TopicDoubt, doubt_id)
    if doubt is None:
        raise HTTPException(status_code=404, detail="Doubt not found.")
    _verify_teacher_assigned_student(db, tp.id, doubt.student_id)

    doubt.teacher_answer = payload.answer_text.strip()
    doubt.answered_by_teacher_id = tp.id
    doubt.answered_at = _utcnow()
    doubt.status = "answered"

    stu = db.get(StudentProfile, doubt.student_id)
    con = db.get(Concept, doubt.concept_id)
    if stu is not None:
        con_title = con.title if con else "your topic"
        NotificationDispatcher(settings).send_in_app(
            db,
            stu.user_id,
            "doubt_answered",
            f"Doubt Answered: {con_title}",
            f"{user.full_name} replied: {doubt.teacher_answer}",
            {"doubt_id": str(doubt.id), "concept_id": str(doubt.concept_id)},
        )

    db.commit()
    db.refresh(doubt)
    return _serialize_doubts(db, [doubt])[0]


def list_admin_doubts(db: Session, status_filter: Optional[str] = None) -> List[TopicDoubtOut]:
    cutoff = _prune_expired_doubts_and_notifications(db)
    stmt = select(TopicDoubt).where(
        or_(TopicDoubt.answered_at.is_(None), TopicDoubt.answered_at > cutoff),
        or_(TopicDoubt.student_read_at.is_(None), TopicDoubt.student_read_at > cutoff),
    )
    if status_filter in ("open", "answered"):
        stmt = stmt.where(TopicDoubt.status == status_filter)
    rows = list(db.scalars(stmt.order_by(TopicDoubt.status.desc(), TopicDoubt.created_at.desc()).limit(100)).all())
    return _serialize_doubts(db, rows)
