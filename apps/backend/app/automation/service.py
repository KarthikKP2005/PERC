from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.service import get_student_progress
from app.automation.notifications import NotificationDispatcher
from app.core.config import Settings
from app.models import (
    AcademicCalendar,
    Assignment,
    Attendance,
    Concept,
    ConceptPerformance,
    ParentProfile,
    StudentParentMapping,
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    TeacherFeedback,
    TeacherIntervention,
    TeacherProfile,
    TeacherStudentMapping,
    TestAttempt,
    User,
    WeeklyReport,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def evaluate_teacher_interventions_for_student(
    db: Session,
    student_id: uuid.UUID,
    settings: Settings,
) -> List[TeacherIntervention]:
    """Flag students with weak concepts, low test scores, or attendance issues for teacher review."""
    dispatcher = NotificationDispatcher(settings)
    weak_perfs = list(
        db.scalars(
            select(ConceptPerformance).where(
                ConceptPerformance.student_id == student_id,
                ConceptPerformance.mastery_status == "requires_attention",
            )
        ).all()
    )

    att_records = list(
        db.scalars(select(Attendance).where(Attendance.student_id == student_id)).all()
    )
    low_attendance = False
    if len(att_records) >= 4:
        present = sum(1 for a in att_records if a.status in ("present", "late"))
        if (present / len(att_records)) * 100.0 < 75.0:
            low_attendance = True

    low_tests = list(
        db.scalars(
            select(TestAttempt)
            .where(
                TestAttempt.student_id == student_id,
                TestAttempt.attempt_mode == "weekly_test",
                TestAttempt.status == "evaluated",
                TestAttempt.accuracy_pct < 40.0,
            )
            .order_by(TestAttempt.submitted_at.desc())
            .limit(2)
        ).all()
    )

    reasons: List[str] = []
    if weak_perfs:
        reasons.append(f"{len(weak_perfs)} concept(s) require immediate attention")
    if low_attendance:
        reasons.append("Attendance dropped below 75%")
    if len(low_tests) >= 2:
        reasons.append("Repeated low weekly test scores (<40%)")

    if not reasons:
        return []

    trigger_reason = "; ".join(reasons)
    weak_ids = [str(p.concept_id) for p in weak_perfs]

    mappings = list(
        db.scalars(
            select(TeacherStudentMapping).where(
                TeacherStudentMapping.student_id == student_id,
                TeacherStudentMapping.is_active.is_(True),
            )
        ).all()
    )
    teacher_ids = {m.teacher_id for m in mappings}
    student = db.get(StudentProfile, student_id)
    stu_user = db.get(User, student.user_id) if student else None
    stu_name = stu_user.full_name if stu_user else "Student"

    created: List[TeacherIntervention] = []
    for tid in teacher_ids:
        existing_pending = db.scalar(
            select(TeacherIntervention).where(
                TeacherIntervention.teacher_id == tid,
                TeacherIntervention.student_id == student_id,
                TeacherIntervention.status == "pending_review",
            )
        )
        if existing_pending is not None:
            existing_pending.trigger_reason = trigger_reason
            existing_pending.weak_concept_ids = weak_ids
            continue

        intervention = TeacherIntervention(
            teacher_id=tid,
            student_id=student_id,
            trigger_reason=trigger_reason,
            weak_concept_ids=weak_ids,
            recommended_action="Assign easy reinforcement practice and review missed questions with student.",
            status="pending_review",
        )
        db.add(intervention)
        created.append(intervention)

        tp = db.get(TeacherProfile, tid)
        if tp:
            dispatcher.send_in_app(
                db,
                tp.user_id,
                "teacher_intervention_alert",
                f"Intervention Alert: {stu_name}",
                trigger_reason,
                {"student_id": str(student_id), "weak_concept_ids": weak_ids},
            )

    return created


def generate_weekly_report_for_student(
    db: Session,
    student_id: uuid.UUID,
    week_start: date,
    week_end: date,
    settings: Settings,
) -> WeeklyReport:
    """Compile a parent-ready weekly academic report and simulate WhatsApp delivery."""
    student = db.get(StudentProfile, student_id)
    if student is None:
        raise ValueError("Student not found.")
    stu_user = db.get(User, student.user_id)
    stu_name = stu_user.full_name if stu_user else "Student"

    progress = get_student_progress(db, student_id, settings)

    att_rows = list(
        db.scalars(
            select(Attendance).where(
                Attendance.student_id == student_id,
                Attendance.attendance_date >= week_start,
                Attendance.attendance_date <= week_end,
            )
        ).all()
    )
    if not att_rows:
        att_rows = list(db.scalars(select(Attendance).where(Attendance.student_id == student_id)).all())

    att_pct = (
        round((sum(1 for a in att_rows if a.status in ("present", "late")) / len(att_rows)) * 100.0, 2)
        if att_rows
        else 0.0
    )

    tests_attempted = [
        {
            "title": t.title,
            "score": t.total_score,
            "max_score": t.max_score,
            "accuracy_pct": t.accuracy_pct,
            "status": t.status,
        }
        for t in progress.test_history
    ]
    avg_test_score = (
        round(sum(t["accuracy_pct"] for t in tests_attempted) / len(tests_attempted), 2)
        if tests_attempted
        else 0.0
    )

    strong_concepts = [
        c.concept_title for c in progress.concept_mastery if c.mastery_status == "strong"
    ]
    weak_concepts = [
        c.concept_title
        for c in progress.concept_mastery
        if c.mastery_status in ("requires_attention", "needs_improvement")
    ]
    chapters_covered = [
        {
            "subject": ch.subject_name,
            "chapter": ch.chapter_title,
            "teaching_completion_pct": ch.teaching_completion_pct,
            "student_mastery_pct": ch.student_mastery_pct,
            "chapter_mastery_pct": ch.chapter_mastery_pct,
            "is_unlocked": ch.is_unlocked,
            "is_passed": ch.is_passed,
        }
        for ch in progress.chapter_progress
    ]

    pending_assignments = [
        a.title
        for a in db.scalars(
            select(Assignment).where(
                Assignment.student_id == student_id,
                Assignment.status.in_(["assigned", "overdue"]),
            )
        ).all()
    ]

    feedback_rows = list(
        db.scalars(
            select(TeacherFeedback)
            .where(
                TeacherFeedback.student_id == student_id,
                TeacherFeedback.requires_parent_visibility.is_(True),
            )
            .order_by(TeacherFeedback.created_at.desc())
            .limit(5)
        ).all()
    )
    feedback_notes = [f.feedback_text for f in feedback_rows]

    today = date.today()
    upcoming_exams = [
        {"title": cal.title, "event_date": str(cal.event_date)}
        for cal in db.scalars(
            select(AcademicCalendar)
            .where(
                AcademicCalendar.class_id == student.class_id,
                AcademicCalendar.event_type == "exam",
                AcademicCalendar.event_date >= today,
            )
            .order_by(AcademicCalendar.event_date.asc())
            .limit(5)
        ).all()
    ]

    summary_json: Dict[str, Any] = {
        "student_name": stu_name,
        "week_start": str(week_start),
        "week_end": str(week_end),
        "attendance_pct": att_pct,
        "chapters_covered": chapters_covered,
        "tests_attempted": tests_attempted,
        "practice_accuracy_pct": progress.practice_accuracy_pct or 0.0,
        "strong_concepts": strong_concepts,
        "weak_concepts": weak_concepts,
        "pending_assignments": pending_assignments,
        "teacher_feedback": feedback_notes,
        "upcoming_examinations": upcoming_exams,
    }

    report = db.scalar(
        select(WeeklyReport).where(
            WeeklyReport.student_id == student_id,
            WeeklyReport.week_start == week_start,
            WeeklyReport.week_end == week_end,
        )
    )
    if report is None:
        report = WeeklyReport(
            student_id=student_id,
            week_start=week_start,
            week_end=week_end,
            summary_json=summary_json,
            attendance_pct=att_pct,
            avg_test_score=avg_test_score,
            practice_accuracy_pct=progress.practice_accuracy_pct or 0.0,
            whatsapp_sim_status="simulated_sent",
            generated_at=_utcnow(),
        )
        db.add(report)
    else:
        report.summary_json = summary_json
        report.attendance_pct = att_pct
        report.avg_test_score = avg_test_score
        report.practice_accuracy_pct = progress.practice_accuracy_pct or 0.0
        report.whatsapp_sim_status = "simulated_sent"
        report.generated_at = _utcnow()

    db.flush()

    # Notify linked parents via in-app + simulated WhatsApp message
    dispatcher = NotificationDispatcher(settings)
    parent_rows = db.execute(
        select(User)
        .join(ParentProfile, ParentProfile.user_id == User.id)
        .join(StudentParentMapping, StudentParentMapping.parent_id == ParentProfile.id)
        .where(StudentParentMapping.student_id == student_id)
    ).all()

    wa_preview = (
        f"[PERC Weekly Report] {stu_name} ({week_start} to {week_end}): "
        f"Attendance {att_pct}%, Practice Accuracy {progress.practice_accuracy_pct or 0.0}%, "
        f"Strong: {', '.join(strong_concepts) or 'Building'}, "
        f"Needs Focus: {', '.join(weak_concepts) or 'None'}."
    )
    for (p_user,) in parent_rows:
        dispatcher.send_in_app(
            db,
            p_user.id,
            "weekly_report_ready",
            f"Weekly Report Ready for {stu_name}",
            wa_preview,
            {"report_id": str(report.id), "student_id": str(student_id)},
        )
        dispatcher.send_whatsapp_simulation(
            db,
            p_user.id,
            p_user.phone,
            f"WhatsApp Report: {stu_name}",
            wa_preview,
            {"report_id": str(report.id), "student_id": str(student_id)},
        )

    return report


def run_exam_reminders_job(
    db: Session,
    settings: Settings,
    days_ahead: int = 7,
) -> int:
    """Create FCM + in-app exam reminders for upcoming AcademicCalendar exams."""
    today = date.today()
    horizon = today + timedelta(days=days_ahead)
    exams = list(
        db.scalars(
            select(AcademicCalendar).where(
                AcademicCalendar.event_type == "exam",
                AcademicCalendar.event_date >= today,
                AcademicCalendar.event_date <= horizon,
            )
        ).all()
    )
    if not exams:
        return 0

    dispatcher = NotificationDispatcher(settings)
    sent_count = 0

    for exam in exams:
        students = list(
            db.scalars(
                select(StudentProfile).where(StudentProfile.class_id == exam.class_id)
            ).all()
        )
        for sp in students:
            if exam.subject_id is not None:
                enrolled = db.scalar(
                    select(StudentSubjectMapping).where(
                        StudentSubjectMapping.student_id == sp.id,
                        StudentSubjectMapping.subject_id == exam.subject_id,
                        StudentSubjectMapping.is_active.is_(True),
                    )
                )
                if enrolled is None:
                    continue

            subj_name = (
                db.scalar(select(Subject.name).where(Subject.id == exam.subject_id))
                if exam.subject_id
                else "Class Exam"
            )
            title = f"Exam Reminder: {exam.title}"
            body = f"{subj_name} exam scheduled on {exam.event_date}. Review weak concepts and pending revisions."
            dispatcher.send_fcm_reminder(
                db,
                sp.user_id,
                "exam_reminder",
                title,
                body,
                {"calendar_id": str(exam.id), "event_date": str(exam.event_date)},
            )
            sent_count += 1

    return sent_count
