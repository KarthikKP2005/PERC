from datetime import date
from typing import List, Optional

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.models import (
    AcademicCalendar,
    Assignment,
    Attendance,
    Chapter,
    ConceptPerformance,
    ParentProfile,
    RevisionSchedule,
    SchoolClass,
    StudentAnswer,
    StudentParentMapping,
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    TeacherIntervention,
    TeacherProfile,
    TeacherStudentMapping,
    Test,
    TestAttempt,
    User,
    WeeklyReport,
)
from app.schemas.dashboard import (
    AdminOverviewOut,
    AdminSubjectSummaryOut,
    LinkedChildSummary,
    ParentOverviewOut,
    StudentOverviewOut,
    TeacherOverviewOut,
    UpcomingExamSummary,
)


def _upcoming_exams(
    db: Session,
    class_id=None,
    limit: int = 5,
    class_ids: Optional[List] = None,
) -> List[UpcomingExamSummary]:
    today = date.today()
    stmt = (
        select(AcademicCalendar, Subject.name)
        .outerjoin(Subject, AcademicCalendar.subject_id == Subject.id)
        .where(AcademicCalendar.event_type == "exam", AcademicCalendar.event_date >= today)
        .order_by(AcademicCalendar.event_date.asc())
        .limit(limit)
    )
    if class_id is not None:
        stmt = stmt.where(AcademicCalendar.class_id == class_id)
    elif class_ids is not None:
        if not class_ids:
            return []
        stmt = stmt.where(AcademicCalendar.class_id.in_(class_ids))

    rows = db.execute(stmt).all()
    return [
        UpcomingExamSummary(
            id=cal.id,
            title=cal.title,
            event_date=cal.event_date,
            subject_name=subject_name,
        )
        for cal, subject_name in rows
    ]


def _calculate_attendance_pct(db: Session, student_id=None) -> Optional[float]:
    total_stmt = select(func.count(Attendance.id))
    present_stmt = select(func.count(Attendance.id)).where(Attendance.status.in_(["present", "late"]))
    if student_id is not None:
        total_stmt = total_stmt.where(Attendance.student_id == student_id)
        present_stmt = present_stmt.where(Attendance.student_id == student_id)

    total = db.scalar(total_stmt) or 0
    if total == 0:
        return None
    present = db.scalar(present_stmt) or 0
    return round((present / total) * 100.0, 2)


def get_admin_overview(db: Session) -> AdminOverviewOut:
    total_students = db.scalar(
        select(func.count(StudentProfile.id))
        .join(User, StudentProfile.user_id == User.id)
        .where(User.is_active.is_(True))
    ) or 0
    total_teachers = db.scalar(
        select(func.count(TeacherProfile.id))
        .join(User, TeacherProfile.user_id == User.id)
        .where(User.is_active.is_(True))
    ) or 0
    active_batches = db.scalar(
        select(func.count(distinct(StudentProfile.batch_name))).where(StudentProfile.batch_name.is_not(None))
    ) or 0
    interventions_pending = db.scalar(
        select(func.count(TeacherIntervention.id)).where(TeacherIntervention.status == "pending_review")
    ) or 0

    avg_accuracy = db.scalar(
        select(func.avg(TestAttempt.accuracy_pct)).where(TestAttempt.status == "evaluated")
    )

    subject_rows = db.execute(
        select(Subject, SchoolClass.name)
        .outerjoin(SchoolClass, Subject.class_id == SchoolClass.id)
        .where(Subject.is_active.is_(True))
        .order_by(Subject.name.asc())
    ).all()
    subject_ids = [subj.id for subj, _ in subject_rows]
    chapter_counts_by_subject = {}
    enrolled_counts_by_subject = {}
    if subject_ids:
        chapter_counts_by_subject = dict(
            db.execute(
                select(Chapter.subject_id, func.count(Chapter.id))
                .where(
                    Chapter.subject_id.in_(subject_ids),
                    Chapter.is_active.is_(True),
                )
                .group_by(Chapter.subject_id)
            ).all()
        )
        enrolled_counts_by_subject = dict(
            db.execute(
                select(
                    StudentSubjectMapping.subject_id,
                    func.count(distinct(StudentSubjectMapping.student_id)),
                )
                .where(
                    StudentSubjectMapping.subject_id.in_(subject_ids),
                    StudentSubjectMapping.is_active.is_(True),
                )
                .group_by(StudentSubjectMapping.subject_id)
            ).all()
        )

    subject_summaries: List[AdminSubjectSummaryOut] = [
        AdminSubjectSummaryOut(
            subject_id=subj.id,
            name=subj.name,
            code=subj.code,
            class_name=cls_name,
            chapters_count=int(chapter_counts_by_subject.get(subj.id, 0)),
            enrolled_students_count=int(enrolled_counts_by_subject.get(subj.id, 0)),
        )
        for subj, cls_name in subject_rows
    ]

    return AdminOverviewOut(
        total_students=total_students,
        total_teachers=total_teachers,
        active_batches=active_batches,
        active_subjects_count=len(subject_summaries),
        attendance_pct=_calculate_attendance_pct(db),
        overall_performance_pct=round(float(avg_accuracy), 2) if avg_accuracy is not None else None,
        interventions_pending=interventions_pending,
        upcoming_examinations=_upcoming_exams(db),
        subject_summaries=subject_summaries,
    )


def get_teacher_overview(db: Session, user: User) -> TeacherOverviewOut:
    teacher = db.scalar(select(TeacherProfile).where(TeacherProfile.user_id == user.id))
    if teacher is None:
        return TeacherOverviewOut(
            teacher_name=user.full_name,
            assigned_students_count=0,
            pending_interventions_count=0,
            pending_evaluations_count=0,
            upcoming_examinations=[],
        )

    assigned_students_count = db.scalar(
        select(func.count(distinct(TeacherStudentMapping.student_id))).where(
            TeacherStudentMapping.teacher_id == teacher.id,
            TeacherStudentMapping.is_active.is_(True),
        )
    ) or 0
    pending_interventions_count = db.scalar(
        select(func.count(TeacherIntervention.id)).where(
            TeacherIntervention.teacher_id == teacher.id,
            TeacherIntervention.status == "pending_review",
        )
    ) or 0
    pending_evaluations_count = db.scalar(
        select(func.count(StudentAnswer.id))
        .join(TestAttempt, StudentAnswer.attempt_id == TestAttempt.id)
        .join(Test, TestAttempt.test_id == Test.id)
        .where(Test.teacher_id == teacher.id, StudentAnswer.is_correct.is_(None))
    ) or 0

    assigned_subject_ids = list(
        db.scalars(
            select(distinct(TeacherStudentMapping.subject_id))
            .join(Subject, TeacherStudentMapping.subject_id == Subject.id)
            .where(
                TeacherStudentMapping.teacher_id == teacher.id,
                TeacherStudentMapping.is_active.is_(True),
                Subject.is_active.is_(True),
            )
        ).all()
    )
    upcoming_exams: List[UpcomingExamSummary] = []
    if assigned_subject_ids:
        today = date.today()
        exam_rows = db.execute(
            select(AcademicCalendar, Subject.name)
            .outerjoin(Subject, AcademicCalendar.subject_id == Subject.id)
            .where(
                AcademicCalendar.event_type == "exam",
                AcademicCalendar.event_date >= today,
                AcademicCalendar.subject_id.in_(assigned_subject_ids),
            )
            .order_by(AcademicCalendar.event_date.asc())
            .limit(5)
        ).all()
        upcoming_exams = [
            UpcomingExamSummary(
                id=cal.id,
                title=cal.title,
                event_date=cal.event_date,
                subject_name=subject_name,
            )
            for cal, subject_name in exam_rows
        ]

    return TeacherOverviewOut(
        teacher_name=user.full_name,
        assigned_students_count=assigned_students_count,
        pending_interventions_count=pending_interventions_count,
        pending_evaluations_count=pending_evaluations_count,
        upcoming_examinations=upcoming_exams,
    )


def get_student_overview(db: Session, user: User) -> StudentOverviewOut:
    student = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if student is None:
        return StudentOverviewOut(
            student_name=user.full_name,
            class_name=None,
            assigned_subjects_count=0,
            available_chapters_count=0,
            weak_concepts_count=0,
            pending_revisions_count=0,
            upcoming_tests_count=0,
        )

    class_name = db.scalar(select(SchoolClass.name).where(SchoolClass.id == student.class_id)) if student.class_id else None

    subject_ids = list(
        db.scalars(
            select(StudentSubjectMapping.subject_id)
            .join(Subject, StudentSubjectMapping.subject_id == Subject.id)
            .where(
                StudentSubjectMapping.student_id == student.id,
                StudentSubjectMapping.is_active.is_(True),
                Subject.is_active.is_(True),
            )
        ).all()
    )
    available_chapters_count = (
        db.scalar(
            select(func.count(Chapter.id)).where(
                Chapter.subject_id.in_(subject_ids),
                Chapter.is_published.is_(True),
                Chapter.is_active.is_(True),
            )
        )
        or 0
        if subject_ids
        else 0
    )
    weak_concepts_count = db.scalar(
        select(func.count(ConceptPerformance.id)).where(
            ConceptPerformance.student_id == student.id,
            ConceptPerformance.mastery_status.in_(["requires_attention", "needs_improvement"]),
        )
    ) or 0
    pending_revisions_count = db.scalar(
        select(func.count(RevisionSchedule.id)).where(
            RevisionSchedule.student_id == student.id,
            RevisionSchedule.status == "pending",
        )
    ) or 0
    upcoming_tests_count = (
        db.scalar(
            select(func.count(Test.id)).where(
                Test.subject_id.in_(subject_ids),
                Test.status == "published",
            )
        )
        or 0
        if subject_ids
        else 0
    )

    return StudentOverviewOut(
        student_name=user.full_name,
        class_name=class_name,
        assigned_subjects_count=len(subject_ids),
        available_chapters_count=available_chapters_count,
        weak_concepts_count=weak_concepts_count,
        pending_revisions_count=pending_revisions_count,
        upcoming_tests_count=upcoming_tests_count,
    )


def get_parent_overview(db: Session, user: User) -> ParentOverviewOut:
    parent = db.scalar(select(ParentProfile).where(ParentProfile.user_id == user.id))
    if parent is None:
        return ParentOverviewOut(parent_name=user.full_name, children=[], upcoming_examinations=[])

    student_rows = db.execute(
        select(StudentProfile, User, SchoolClass.name)
        .join(StudentParentMapping, StudentParentMapping.student_id == StudentProfile.id)
        .join(User, StudentProfile.user_id == User.id)
        .outerjoin(SchoolClass, StudentProfile.class_id == SchoolClass.id)
        .where(StudentParentMapping.parent_id == parent.id)
    ).all()

    children: List[LinkedChildSummary] = []
    class_ids = set()
    for student, student_user, class_name in student_rows:
        if student.class_id:
            class_ids.add(student.class_id)
        weak_count = db.scalar(
            select(func.count(ConceptPerformance.id)).where(
                ConceptPerformance.student_id == student.id,
                ConceptPerformance.mastery_status.in_(["requires_attention", "needs_improvement"]),
            )
        ) or 0
        pending_assignments = db.scalar(
            select(func.count(Assignment.id)).where(
                Assignment.student_id == student.id,
                Assignment.status.in_(["assigned", "overdue"]),
            )
        ) or 0
        latest_report_date = db.scalar(
            select(WeeklyReport.week_end)
            .where(WeeklyReport.student_id == student.id)
            .order_by(WeeklyReport.week_end.desc())
            .limit(1)
        )
        children.append(
            LinkedChildSummary(
                student_id=student.id,
                full_name=student_user.full_name,
                class_name=class_name,
                attendance_pct=_calculate_attendance_pct(db, student.id),
                weak_concepts_count=weak_count,
                pending_assignments_count=pending_assignments,
                latest_weekly_report_date=latest_report_date,
            )
        )

    exams = _upcoming_exams(db, class_ids=list(class_ids))
    return ParentOverviewOut(
        parent_name=user.full_name,
        children=children,
        upcoming_examinations=exams,
    )
