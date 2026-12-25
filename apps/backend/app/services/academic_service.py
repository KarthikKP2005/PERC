import uuid
from datetime import date, datetime, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import delete, distinct, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.services.auth_provisioning import (
    delete_supabase_auth_user,
    provision_supabase_auth_user,
    update_supabase_auth_user,
)
from app.services.chapter_mastery_service import (
    DEFAULT_PASSING_THRESHOLD_PCT,
    ensure_all_student_progressions,
    ensure_student_subject_progression,
    require_chapter_unlocked,
)
from app.models import (
    AIDoubtMessage,
    AIDoubtSession,
    Assignment,
    Attendance,
    Chapter,
    Concept,
    ConceptPerformance,
    ConceptTeachingProgress,
    LearningMaterial,
    Notification,
    ParentProfile,
    RevisionSchedule,
    SchoolClass,
    StudentAnswer,
    StudentChapterMastery,
    StudentParentMapping,
    StudentProfile,
    StudentQuestionExposure,
    StudentSubjectMapping,
    Subject,
    TeacherFeedback,
    TeacherIntervention,
    TeacherProfile,
    TeacherStudentMapping,
    Test,
    TestAttempt,
    TestAttemptQuestion,
    TopicDoubt,
    TopicDoubtMessage,
    User,
    WeeklyReport,
)
from app.schemas.academic import (
    ChapterCreate,
    ChapterUpdate,
    ClassCreate,
    ClassUpdate,
    ConceptCreate,
    ConceptOut,
    ConceptUpdate,
    EducationBoard,
    LearningMaterialCreate,
    LearningMaterialUpdate,
    StudentAcademicBundleOut,
    StudentChapterDetailOut,
    StudentChapterProgressSummaryOut,
    StudentConceptDetailOut,
    StudentCreate,
    StudentMaterialOut,
    StudentOut,
    StudentStatusUpdate,
    StudentSubjectMappingCreate,
    StudentSubjectMappingOut,
    SubjectCreate,
    SubjectUpdate,
    TeacherAcademicBundleOut,
    TeacherAssignedStudentOut,
    TeacherCreate,
    TeacherOut,
    TeacherStudentAllocationCreate,
    TeacherStudentAllocationOut,
    TeacherUpdate,
    TeachingStatusOut,
    TeachingStatusUpdate,
    format_board_display,
)
from app.services.storage_service import create_signed_material_url, validate_chapter_storage_path


def _get_or_404(db: Session, model, entity_id: uuid.UUID, label: str):
    obj = db.get(model, entity_id)
    if obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{label} not found.")
    return obj


# ------------------------------------------------------------------------------
# Classes & Subjects
# ------------------------------------------------------------------------------
def list_classes(db: Session) -> List[SchoolClass]:
    return list(db.scalars(select(SchoolClass).order_by(SchoolClass.academic_year.desc(), SchoolClass.name.asc())).all())


def create_class(db: Session, payload: ClassCreate) -> SchoolClass:
    obj = SchoolClass(**payload.model_dump())
    db.add(obj)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Class already exists for that board and academic year.") from exc
    db.refresh(obj)
    return obj


def update_class(db: Session, class_id: uuid.UUID, payload: ClassUpdate) -> SchoolClass:
    obj = _get_or_404(db, SchoolClass, class_id, "Class")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


def list_subjects(
    db: Session,
    class_id: Optional[uuid.UUID] = None,
    include_archived: bool = False,
) -> List[Subject]:
    stmt = select(Subject).order_by(Subject.is_active.desc(), Subject.name.asc())
    if not include_archived:
        stmt = stmt.where(Subject.is_active.is_(True))
    if class_id:
        stmt = stmt.where(Subject.class_id == class_id)
    return list(db.scalars(stmt).all())


def create_subject(db: Session, payload: SubjectCreate) -> Subject:
    _get_or_404(db, SchoolClass, payload.class_id, "Class")
    obj = Subject(**payload.model_dump())
    db.add(obj)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Subject code already exists for this class.") from exc
    db.refresh(obj)
    return obj


def update_subject(db: Session, subject_id: uuid.UUID, payload: SubjectUpdate) -> Subject:
    obj = _get_or_404(db, Subject, subject_id, "Subject")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


def set_subject_active(db: Session, subject_id: uuid.UUID, is_active: bool) -> Subject:
    obj = _get_or_404(db, Subject, subject_id, "Subject")
    obj.is_active = is_active
    db.commit()
    db.refresh(obj)
    return obj


# ------------------------------------------------------------------------------
# Chapters & Concepts (Admin Management)
# ------------------------------------------------------------------------------
def list_chapters(db: Session, subject_id: Optional[uuid.UUID] = None) -> List[Chapter]:
    stmt = select(Chapter).order_by(Chapter.chapter_number.asc())
    if subject_id:
        stmt = stmt.where(Chapter.subject_id == subject_id)
    return list(db.scalars(stmt).all())


def _sync_subject_progression_for_enrolled_students(db: Session, subject_id: uuid.UUID) -> None:
    student_ids = list(
        db.scalars(
            select(StudentSubjectMapping.student_id).where(
                StudentSubjectMapping.subject_id == subject_id,
                StudentSubjectMapping.is_active.is_(True),
            )
        ).all()
    )
    for sid in student_ids:
        ensure_student_subject_progression(db, sid, subject_id)


def create_chapter(db: Session, payload: ChapterCreate) -> Chapter:
    _get_or_404(db, Subject, payload.subject_id, "Subject")
    obj = Chapter(**payload.model_dump())
    db.add(obj)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Chapter number already exists in this subject.") from exc
    if obj.is_published and obj.is_active:
        _sync_subject_progression_for_enrolled_students(db, obj.subject_id)
    db.commit()
    db.refresh(obj)
    return obj


def update_chapter(db: Session, chapter_id: uuid.UUID, payload: ChapterUpdate) -> Chapter:
    obj = _get_or_404(db, Chapter, chapter_id, "Chapter")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.flush()
    if obj.is_published and obj.is_active:
        _sync_subject_progression_for_enrolled_students(db, obj.subject_id)
    db.commit()
    db.refresh(obj)
    return obj


def list_concepts(db: Session, chapter_id: Optional[uuid.UUID] = None) -> List[Concept]:
    stmt = select(Concept).order_by(Concept.order_index.asc())
    if chapter_id:
        stmt = stmt.where(Concept.chapter_id == chapter_id)
    return list(db.scalars(stmt).all())


def create_concept(db: Session, payload: ConceptCreate) -> Concept:
    _get_or_404(db, Chapter, payload.chapter_id, "Chapter")
    obj = Concept(**payload.model_dump())
    db.add(obj)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Concept order index already exists in this chapter.") from exc
    db.refresh(obj)
    return obj


def update_concept(db: Session, concept_id: uuid.UUID, payload: ConceptUpdate) -> Concept:
    obj = _get_or_404(db, Concept, concept_id, "Concept")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


# ------------------------------------------------------------------------------
# Learning Materials (Admin & Scoped Teacher)
# ------------------------------------------------------------------------------
def list_materials_admin(db: Session, chapter_id: Optional[uuid.UUID] = None) -> List[LearningMaterial]:
    stmt = select(LearningMaterial).order_by(LearningMaterial.created_at.desc())
    if chapter_id:
        stmt = stmt.where(LearningMaterial.chapter_id == chapter_id)
    return list(db.scalars(stmt).all())


def create_material_admin(db: Session, admin_user: User, payload: LearningMaterialCreate) -> LearningMaterial:
    chapter = _get_or_404(db, Chapter, payload.chapter_id, "Chapter")
    if payload.concept_id:
        concept = _get_or_404(db, Concept, payload.concept_id, "Concept")
        if concept.chapter_id != chapter.id:
            raise HTTPException(status_code=400, detail="Concept does not belong to the selected chapter.")
    obj = LearningMaterial(**payload.model_dump(), uploaded_by=admin_user.id)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def update_material_admin(db: Session, material_id: uuid.UUID, payload: LearningMaterialUpdate) -> LearningMaterial:
    obj = _get_or_404(db, LearningMaterial, material_id, "LearningMaterial")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


# ------------------------------------------------------------------------------
# Students, Teachers & Allocations (Admin)
# ------------------------------------------------------------------------------
def list_students(db: Session) -> List[StudentOut]:
    rows = db.execute(
        select(StudentProfile, User, SchoolClass.name)
        .join(User, StudentProfile.user_id == User.id)
        .outerjoin(SchoolClass, StudentProfile.class_id == SchoolClass.id)
        .order_by(User.full_name.asc())
    ).all()

    results: List[StudentOut] = []
    for sp, u, class_name in rows:
        subject_ids = list(
            db.scalars(
                select(StudentSubjectMapping.subject_id).where(
                    StudentSubjectMapping.student_id == sp.id,
                    StudentSubjectMapping.is_active.is_(True),
                )
            ).all()
        )
        parent_rows = db.execute(
            select(User.full_name, User.phone)
            .join(ParentProfile, ParentProfile.user_id == User.id)
            .join(StudentParentMapping, StudentParentMapping.parent_id == ParentProfile.id)
            .where(StudentParentMapping.student_id == sp.id)
            .order_by(StudentParentMapping.is_primary.desc())
        ).all()
        parent_names = [row[0] for row in parent_rows]
        parent_phones = [row[1] for row in parent_rows if row[1]]
        results.append(
            StudentOut(
                student_id=sp.id,
                user_id=u.id,
                email=u.email,
                full_name=u.full_name,
                phone=u.phone,
                class_id=sp.class_id,
                class_name=class_name,
                academic_year=sp.academic_year,
                education_board=sp.education_board,  # type: ignore[arg-type]
                other_board_name=sp.other_board_name,
                board_display=format_board_display(sp.education_board, sp.other_board_name),
                batch_name=sp.batch_name,
                roll_number=sp.roll_number,
                joining_date=sp.joining_date,
                is_active=u.is_active,
                subject_ids=subject_ids,
                parent_names=parent_names,
                parent_phones=parent_phones,
            )
        )
    return results


def create_student(
    db: Session, payload: StudentCreate, settings: Optional[Settings] = None
) -> StudentOut:
    school_class = _get_or_404(db, SchoolClass, payload.class_id, "Class")
    if db.scalar(select(User).where(User.email == payload.email.lower())):
        raise HTTPException(status_code=409, detail="A user with this email already exists.")

    active_settings = settings or get_settings()
    student_user_id = provision_supabase_auth_user(
        email=payload.email,
        full_name=payload.full_name,
        role="student",
        settings=active_settings,
        explicit_auth_user_id=payload.auth_user_id,
        password=payload.password,
    )
    user = User(
        id=student_user_id,
        email=payload.email.lower(),
        full_name=payload.full_name,
        phone=payload.phone,
        role="student",
        is_active=True,
    )
    db.add(user)
    db.flush()

    student = StudentProfile(
        user_id=user.id,
        class_id=school_class.id,
        academic_year=payload.academic_year,
        education_board=payload.education_board,
        other_board_name=payload.other_board_name,
        batch_name=payload.batch_name,
        roll_number=payload.roll_number,
        joining_date=payload.joining_date or date.today(),
    )
    db.add(student)
    db.flush()

    for subj_id in payload.subject_ids:
        subj = _get_or_404(db, Subject, subj_id, "Subject")
        if not subj.is_active:
            raise HTTPException(status_code=400, detail=f"Cannot enroll student in archived subject ({subj.name}).")
        if subj.class_id != school_class.id:
            raise HTTPException(status_code=400, detail="Cannot enroll student in a subject from a different class.")
        db.add(
            StudentSubjectMapping(
                student_id=student.id,
                subject_id=subj.id,
                academic_year=payload.academic_year,
                is_active=True,
            )
        )
        ensure_student_subject_progression(db, student.id, subj.id)

    parent_names: List[str] = []
    parent_phones: List[str] = []
    if payload.parent:
        parent_user = db.scalar(select(User).where(User.email == payload.parent.email.lower()))
        if parent_user is None:
            parent_user_id = provision_supabase_auth_user(
                email=payload.parent.email,
                full_name=payload.parent.full_name,
                role="parent",
                settings=active_settings,
                password=payload.parent.password,
            )
            parent_user = User(
                id=parent_user_id,
                email=payload.parent.email.lower(),
                full_name=payload.parent.full_name,
                phone=payload.parent.phone,
                role="parent",
                is_active=True,
            )
            db.add(parent_user)
            db.flush()
        elif parent_user.role != "parent":
            raise HTTPException(status_code=400, detail="Provided parent email belongs to a non-parent user.")
        elif payload.parent.phone:
            parent_user.phone = payload.parent.phone

        parent_profile = db.scalar(select(ParentProfile).where(ParentProfile.user_id == parent_user.id))
        if parent_profile is None:
            parent_profile = ParentProfile(user_id=parent_user.id)
            db.add(parent_profile)
            db.flush()

        db.add(
            StudentParentMapping(
                student_id=student.id,
                parent_id=parent_profile.id,
                relationship_type=payload.parent.relationship,
                is_primary=True,
            )
        )
        parent_names.append(parent_user.full_name)
        if parent_user.phone:
            parent_phones.append(parent_user.phone)

    db.commit()
    return StudentOut(
        student_id=student.id,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        class_id=school_class.id,
        class_name=school_class.name,
        academic_year=student.academic_year,
        education_board=student.education_board,  # type: ignore[arg-type]
        other_board_name=student.other_board_name,
        board_display=format_board_display(student.education_board, student.other_board_name),
        batch_name=student.batch_name,
        roll_number=student.roll_number,
        joining_date=student.joining_date,
        is_active=user.is_active,
        subject_ids=payload.subject_ids,
        parent_names=parent_names,
        parent_phones=parent_phones,
    )


def update_student_status(
    db: Session,
    student_id: uuid.UUID,
    payload: StudentStatusUpdate,
    settings: Optional[Settings] = None,
) -> StudentOut:
    student = _get_or_404(db, StudentProfile, student_id, "Student")
    user = _get_or_404(db, User, student.user_id, "User")
    active_settings = settings or get_settings()

    cleaned_name = payload.full_name.strip() if payload.full_name is not None else None
    if cleaned_name is not None and len(cleaned_name) < 2:
        raise HTTPException(status_code=400, detail="Full name must be at least 2 characters.")
    if payload.password is not None and not payload.password.strip():
        raise HTTPException(status_code=400, detail="Password cannot be blank whitespace.")

    if cleaned_name is not None or payload.password is not None:
        update_supabase_auth_user(
            auth_user_id=user.id,
            settings=active_settings,
            full_name=cleaned_name,
            password=payload.password,
        )

    if cleaned_name is not None:
        user.full_name = cleaned_name
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.class_id is not None:
        _get_or_404(db, SchoolClass, payload.class_id, "Class")
        student.class_id = payload.class_id
    if payload.batch_name is not None:
        student.batch_name = payload.batch_name
    if payload.education_board is not None:
        student.education_board = payload.education_board
        student.other_board_name = payload.other_board_name
    if payload.parent_phone is not None:
        parent_user = db.scalar(
            select(User)
            .join(ParentProfile, ParentProfile.user_id == User.id)
            .join(StudentParentMapping, StudentParentMapping.parent_id == ParentProfile.id)
            .where(StudentParentMapping.student_id == student.id)
            .order_by(StudentParentMapping.is_primary.desc())
        )
        if parent_user is None:
            raise HTTPException(
                status_code=400,
                detail="No parent account is linked to this student yet.",
            )
        parent_user.phone = payload.parent_phone
    db.commit()

    return next(s for s in list_students(db) if s.student_id == student_id)


def delete_student(
    db: Session,
    student_id: uuid.UUID,
    settings: Optional[Settings] = None,
) -> None:
    """Permanently remove a student account and student-owned dependent records."""
    student = _get_or_404(db, StudentProfile, student_id, "Student")
    user = _get_or_404(db, User, student.user_id, "User")
    active_settings = settings or get_settings()

    # Delete Auth user first only after we know records exist; if DB fails we raise before commit
    attempt_ids = list(
        db.scalars(select(TestAttempt.id).where(TestAttempt.student_id == student.id)).all()
    )
    doubt_ids = list(
        db.scalars(select(TopicDoubt.id).where(TopicDoubt.student_id == student.id)).all()
    )
    ai_session_ids = list(
        db.scalars(select(AIDoubtSession.id).where(AIDoubtSession.student_id == student.id)).all()
    )

    if attempt_ids:
        db.execute(delete(StudentAnswer).where(StudentAnswer.attempt_id.in_(attempt_ids)))
        db.execute(delete(TestAttemptQuestion).where(TestAttemptQuestion.attempt_id.in_(attempt_ids)))
    db.execute(delete(TestAttempt).where(TestAttempt.student_id == student.id))

    if doubt_ids:
        db.execute(delete(TopicDoubtMessage).where(TopicDoubtMessage.doubt_id.in_(doubt_ids)))
    db.execute(delete(TopicDoubtMessage).where(TopicDoubtMessage.sender_user_id == user.id))
    db.execute(delete(TopicDoubt).where(TopicDoubt.student_id == student.id))

    if ai_session_ids:
        db.execute(delete(AIDoubtMessage).where(AIDoubtMessage.session_id.in_(ai_session_ids)))
    db.execute(delete(AIDoubtSession).where(AIDoubtSession.student_id == student.id))

    db.execute(delete(StudentChapterMastery).where(StudentChapterMastery.student_id == student.id))
    db.execute(delete(StudentQuestionExposure).where(StudentQuestionExposure.student_id == student.id))
    db.execute(delete(ConceptPerformance).where(ConceptPerformance.student_id == student.id))
    db.execute(delete(RevisionSchedule).where(RevisionSchedule.student_id == student.id))
    db.execute(delete(Attendance).where(Attendance.student_id == student.id))
    db.execute(delete(TeacherFeedback).where(TeacherFeedback.student_id == student.id))
    db.execute(delete(TeacherIntervention).where(TeacherIntervention.student_id == student.id))
    db.execute(delete(WeeklyReport).where(WeeklyReport.student_id == student.id))
    db.execute(delete(Assignment).where(Assignment.student_id == student.id))
    db.execute(delete(StudentSubjectMapping).where(StudentSubjectMapping.student_id == student.id))
    db.execute(delete(TeacherStudentMapping).where(TeacherStudentMapping.student_id == student.id))
    db.execute(delete(StudentParentMapping).where(StudentParentMapping.student_id == student.id))
    db.execute(delete(Notification).where(Notification.recipient_user_id == user.id))
    db.execute(
        update(TopicDoubt)
        .where(TopicDoubt.resolved_by_user_id == user.id)
        .values(resolved_by_user_id=None)
    )

    user_id_to_delete = user.id
    db.delete(student)
    db.delete(user)
    db.commit()

    delete_supabase_auth_user(user_id_to_delete, active_settings)


def list_teachers(db: Session) -> List[TeacherOut]:
    rows = db.execute(
        select(TeacherProfile, User).join(User, TeacherProfile.user_id == User.id).order_by(User.full_name.asc())
    ).all()
    results: List[TeacherOut] = []
    for tp, u in rows:
        count = (
            db.scalar(
                select(func.count(distinct(TeacherStudentMapping.student_id))).where(
                    TeacherStudentMapping.teacher_id == tp.id,
                    TeacherStudentMapping.is_active.is_(True),
                )
            )
            or 0
        )
        results.append(
            TeacherOut(
                teacher_id=tp.id,
                user_id=u.id,
                email=u.email,
                full_name=u.full_name,
                phone=u.phone,
                employee_code=tp.employee_code,
                subject_expertise=tp.subject_expertise or [],
                qualification=tp.qualification,
                is_active=u.is_active,
                assigned_student_count=count,
            )
        )
    return results


def create_teacher(
    db: Session, payload: TeacherCreate, settings: Optional[Settings] = None
) -> TeacherOut:
    if db.scalar(select(User).where(User.email == payload.email.lower())):
        raise HTTPException(status_code=409, detail="A user with this email already exists.")
    active_settings = settings or get_settings()
    teacher_user_id = provision_supabase_auth_user(
        email=payload.email,
        full_name=payload.full_name,
        role="teacher",
        settings=active_settings,
        explicit_auth_user_id=payload.auth_user_id,
        password=payload.password,
    )
    user = User(
        id=teacher_user_id,
        email=payload.email.lower(),
        full_name=payload.full_name,
        phone=payload.phone,
        role="teacher",
        is_active=True,
    )
    db.add(user)
    db.flush()
    tp = TeacherProfile(
        user_id=user.id,
        employee_code=payload.employee_code,
        subject_expertise=payload.subject_expertise,
        qualification=payload.qualification,
    )
    db.add(tp)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Employee code already exists.") from exc
    return TeacherOut(
        teacher_id=tp.id,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        employee_code=tp.employee_code,
        subject_expertise=tp.subject_expertise or [],
        qualification=tp.qualification,
        is_active=user.is_active,
        assigned_student_count=0,
    )


def update_teacher(
    db: Session,
    teacher_id: uuid.UUID,
    payload: TeacherUpdate,
    settings: Optional[Settings] = None,
) -> TeacherOut:
    tp = _get_or_404(db, TeacherProfile, teacher_id, "Teacher")
    user = _get_or_404(db, User, tp.user_id, "User")
    active_settings = settings or get_settings()

    cleaned_name = payload.full_name.strip() if payload.full_name is not None else None
    if cleaned_name is not None and len(cleaned_name) < 2:
        raise HTTPException(status_code=400, detail="Full name must be at least 2 characters.")
    if payload.password is not None and not payload.password.strip():
        raise HTTPException(status_code=400, detail="Password cannot be blank whitespace.")

    if cleaned_name is not None or payload.password is not None:
        update_supabase_auth_user(
            auth_user_id=user.id,
            settings=active_settings,
            full_name=cleaned_name,
            password=payload.password,
        )

    if cleaned_name is not None:
        user.full_name = cleaned_name
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.employee_code is not None:
        tp.employee_code = payload.employee_code
    if payload.qualification is not None:
        tp.qualification = payload.qualification
    if payload.subject_expertise is not None:
        tp.subject_expertise = payload.subject_expertise

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Employee code already exists.") from exc

    return next(t for t in list_teachers(db) if t.teacher_id == teacher_id)


def delete_teacher(
    db: Session,
    teacher_id: uuid.UUID,
    admin_user_id: uuid.UUID,
    settings: Optional[Settings] = None,
) -> None:
    """Permanently remove a teacher account. Refuses if the teacher still owns published/historical tests."""
    tp = _get_or_404(db, TeacherProfile, teacher_id, "Teacher")
    user = _get_or_404(db, User, tp.user_id, "User")
    active_settings = settings or get_settings()

    owned_tests = db.scalar(select(func.count(Test.id)).where(Test.teacher_id == tp.id)) or 0
    if owned_tests > 0:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Cannot delete teacher while {owned_tests} question paper set(s) are linked to this account. "
                "Deactivate the teacher instead to preserve historical student test records."
            ),
        )

    # Reassign uploaded learning materials to acting admin so curriculum stays intact
    db.execute(
        update(LearningMaterial)
        .where(LearningMaterial.uploaded_by == user.id)
        .values(uploaded_by=admin_user_id)
    )
    # Detach nullable teacher references on doubts & interventions
    db.execute(
        update(TopicDoubt)
        .where(TopicDoubt.answered_by_teacher_id == tp.id)
        .values(answered_by_teacher_id=None)
    )
    db.execute(
        update(TopicDoubt)
        .where(TopicDoubt.assigned_teacher_id == tp.id)
        .values(assigned_teacher_id=None)
    )
    db.execute(
        update(TopicDoubt)
        .where(TopicDoubt.resolved_by_user_id == user.id)
        .values(resolved_by_user_id=None)
    )
    db.execute(
        update(TeacherIntervention)
        .where(TeacherIntervention.reviewed_by == tp.id)
        .values(reviewed_by=None)
    )

    # Remove teacher-scoped links & authored messages/rows
    db.execute(delete(TopicDoubtMessage).where(TopicDoubtMessage.sender_user_id == user.id))
    db.execute(delete(TeacherStudentMapping).where(TeacherStudentMapping.teacher_id == tp.id))
    db.execute(delete(ConceptTeachingProgress).where(ConceptTeachingProgress.teacher_id == tp.id))
    db.execute(delete(TeacherFeedback).where(TeacherFeedback.teacher_id == tp.id))
    db.execute(delete(TeacherIntervention).where(TeacherIntervention.teacher_id == tp.id))
    db.execute(delete(Attendance).where(Attendance.teacher_id == tp.id))
    db.execute(delete(Assignment).where(Assignment.teacher_id == tp.id))
    db.execute(delete(Notification).where(Notification.recipient_user_id == user.id))

    user_id_to_delete = user.id
    db.delete(tp)
    db.delete(user)
    db.commit()

    delete_supabase_auth_user(user_id_to_delete, active_settings)


def list_teacher_student_allocations(db: Session) -> List[TeacherStudentAllocationOut]:
    rows = db.execute(
        select(TeacherStudentMapping, Subject.name)
        .join(Subject, TeacherStudentMapping.subject_id == Subject.id)
        .order_by(TeacherStudentMapping.created_at.desc())
    ).all()
    results: List[TeacherStudentAllocationOut] = []
    for m, subj_name in rows:
        t_name = db.scalar(
            select(User.full_name).join(TeacherProfile, TeacherProfile.user_id == User.id).where(TeacherProfile.id == m.teacher_id)
        ) or ""
        s_name = db.scalar(
            select(User.full_name).join(StudentProfile, StudentProfile.user_id == User.id).where(StudentProfile.id == m.student_id)
        ) or ""
        results.append(
            TeacherStudentAllocationOut(
                id=m.id,
                teacher_id=m.teacher_id,
                teacher_name=t_name,
                student_id=m.student_id,
                student_name=s_name,
                subject_id=m.subject_id,
                subject_name=subj_name,
                academic_year=m.academic_year,
                is_active=m.is_active,
            )
        )
    return results


def allocate_teacher_student(db: Session, payload: TeacherStudentAllocationCreate) -> TeacherStudentAllocationOut:
    _get_or_404(db, TeacherProfile, payload.teacher_id, "Teacher")
    student = _get_or_404(db, StudentProfile, payload.student_id, "Student")
    subject = _get_or_404(db, Subject, payload.subject_id, "Subject")
    if not subject.is_active:
        raise HTTPException(status_code=400, detail="Cannot allocate an archived subject.")
    if student.class_id and subject.class_id != student.class_id:
        raise HTTPException(
            status_code=400,
            detail="Selected subject does not belong to the student's enrolled class.",
        )

    existing = db.scalar(
        select(TeacherStudentMapping).where(
            TeacherStudentMapping.teacher_id == payload.teacher_id,
            TeacherStudentMapping.student_id == payload.student_id,
            TeacherStudentMapping.subject_id == payload.subject_id,
        )
    )
    if existing:
        existing.is_active = True
        existing.academic_year = payload.academic_year
    else:
        existing = TeacherStudentMapping(**payload.model_dump(), is_active=True)
        db.add(existing)
    db.commit()
    return next(a for a in list_teacher_student_allocations(db) if a.id == existing.id)


def deactivate_teacher_student_allocation(db: Session, allocation_id: uuid.UUID) -> None:
    obj = _get_or_404(db, TeacherStudentMapping, allocation_id, "Allocation")
    obj.is_active = False
    db.commit()


def list_student_subject_mappings(db: Session, student_id: Optional[uuid.UUID] = None) -> List[StudentSubjectMappingOut]:
    stmt = (
        select(StudentSubjectMapping, User.full_name, Subject.name)
        .join(StudentProfile, StudentSubjectMapping.student_id == StudentProfile.id)
        .join(User, StudentProfile.user_id == User.id)
        .join(Subject, StudentSubjectMapping.subject_id == Subject.id)
    )
    if student_id:
        stmt = stmt.where(StudentSubjectMapping.student_id == student_id)
    rows = db.execute(stmt).all()
    return [
        StudentSubjectMappingOut(
            id=m.id,
            student_id=m.student_id,
            student_name=s_name,
            subject_id=m.subject_id,
            subject_name=subj_name,
            academic_year=m.academic_year,
            is_active=m.is_active,
        )
        for m, s_name, subj_name in rows
    ]


def map_student_subject(db: Session, payload: StudentSubjectMappingCreate) -> StudentSubjectMappingOut:
    student = _get_or_404(db, StudentProfile, payload.student_id, "Student")
    subject = _get_or_404(db, Subject, payload.subject_id, "Subject")
    if not subject.is_active:
        raise HTTPException(status_code=400, detail="Cannot enroll a student in an archived subject.")
    if student.class_id and subject.class_id != student.class_id:
        raise HTTPException(
            status_code=400,
            detail="Cannot enroll student in a subject from a different class.",
        )

    existing = db.scalar(
        select(StudentSubjectMapping).where(
            StudentSubjectMapping.student_id == payload.student_id,
            StudentSubjectMapping.subject_id == payload.subject_id,
        )
    )
    if existing:
        existing.is_active = True
        existing.academic_year = payload.academic_year
    else:
        existing = StudentSubjectMapping(**payload.model_dump(), is_active=True)
        db.add(existing)
    db.flush()
    ensure_student_subject_progression(db, payload.student_id, payload.subject_id)
    db.commit()
    return next(m for m in list_student_subject_mappings(db) if m.id == existing.id)


def deactivate_student_subject_mapping(db: Session, mapping_id: uuid.UUID) -> None:
    obj = _get_or_404(db, StudentSubjectMapping, mapping_id, "StudentSubjectMapping")
    obj.is_active = False
    db.commit()


# ------------------------------------------------------------------------------
# Scoped Teacher Academic Workflows
# ------------------------------------------------------------------------------
def _require_teacher_profile(db: Session, user: User) -> TeacherProfile:
    tp = db.scalar(select(TeacherProfile).where(TeacherProfile.user_id == user.id))
    if tp is None:
        raise HTTPException(status_code=403, detail="Teacher profile not linked to this account.")
    return tp


def _teacher_assigned_subject_ids(db: Session, teacher_id: uuid.UUID) -> List[uuid.UUID]:
    return list(
        db.scalars(
            select(distinct(TeacherStudentMapping.subject_id))
            .join(Subject, TeacherStudentMapping.subject_id == Subject.id)
            .where(
                TeacherStudentMapping.teacher_id == teacher_id,
                TeacherStudentMapping.is_active.is_(True),
                Subject.is_active.is_(True),
            )
        ).all()
    )


def get_teacher_assigned_students(db: Session, user: User) -> List[TeacherAssignedStudentOut]:
    tp = _require_teacher_profile(db, user)
    rows = db.execute(
        select(TeacherStudentMapping, StudentProfile, User, SchoolClass.name, Subject.name)
        .join(StudentProfile, TeacherStudentMapping.student_id == StudentProfile.id)
        .join(User, StudentProfile.user_id == User.id)
        .outerjoin(SchoolClass, StudentProfile.class_id == SchoolClass.id)
        .join(Subject, TeacherStudentMapping.subject_id == Subject.id)
        .where(
            TeacherStudentMapping.teacher_id == tp.id,
            TeacherStudentMapping.is_active.is_(True),
            User.is_active.is_(True),
            Subject.is_active.is_(True),
        )
        .order_by(User.full_name.asc())
    ).all()

    student_ids = list({sp.id for _, sp, _, _, _ in rows})
    parent_by_student: dict[uuid.UUID, tuple[str, Optional[str]]] = {}
    if student_ids:
        p_rows = db.execute(
            select(StudentParentMapping.student_id, User.full_name, User.phone, StudentParentMapping.is_primary)
            .join(ParentProfile, ParentProfile.id == StudentParentMapping.parent_id)
            .join(User, User.id == ParentProfile.user_id)
            .where(StudentParentMapping.student_id.in_(student_ids))
            .order_by(StudentParentMapping.is_primary.desc())
        ).all()
        for sid, p_name, p_phone, _ in p_rows:
            existing = parent_by_student.get(sid)
            if existing is None or (not existing[1] and p_phone):
                parent_by_student[sid] = (p_name, p_phone)

    return [
        TeacherAssignedStudentOut(
            student_id=sp.id,
            full_name=u.full_name,
            email=u.email,
            class_id=sp.class_id,
            class_name=c_name,
            education_board=sp.education_board,  # type: ignore[arg-type]
            other_board_name=sp.other_board_name,
            board_display=format_board_display(sp.education_board, sp.other_board_name),
            batch_name=sp.batch_name,
            subject_id=tsm.subject_id,
            subject_name=subj_name,
            parent_name=parent_by_student.get(sp.id, (None, None))[0],
            parent_phone=parent_by_student.get(sp.id, (None, None))[1],
        )
        for tsm, sp, u, c_name, subj_name in rows
    ]


def get_teacher_academic_bundle(db: Session, user: User) -> TeacherAcademicBundleOut:
    tp = _require_teacher_profile(db, user)
    subject_ids = _teacher_assigned_subject_ids(db, tp.id)
    if not subject_ids:
        return TeacherAcademicBundleOut(subjects=[], chapters=[], concepts=[], materials=[])

    subjects = list(
        db.scalars(
            select(Subject)
            .where(Subject.id.in_(subject_ids), Subject.is_active.is_(True))
            .order_by(Subject.name.asc())
        ).all()
    )
    chapters = list(
        db.scalars(
            select(Chapter)
            .where(Chapter.subject_id.in_(subject_ids), Chapter.is_active.is_(True))
            .order_by(Chapter.chapter_number.asc())
        ).all()
    )
    chapter_ids = [c.id for c in chapters]
    concepts_raw = (
        list(
            db.scalars(
                select(Concept)
                .where(Concept.chapter_id.in_(chapter_ids), Concept.is_active.is_(True))
                .order_by(Concept.order_index.asc())
            ).all()
        )
        if chapter_ids
        else []
    )
    taught_ids = set(
        db.scalars(
            select(ConceptTeachingProgress.concept_id).where(
                ConceptTeachingProgress.teacher_id == tp.id,
                ConceptTeachingProgress.is_completed.is_(True),
            )
        ).all()
    )
    concepts = [
        ConceptOut(
            id=c.id,
            chapter_id=c.chapter_id,
            order_index=c.order_index,
            title=c.title,
            simple_explanation=c.simple_explanation,
            detailed_explanation=c.detailed_explanation,
            examples=c.examples,
            formulas_definitions=c.formulas_definitions,
            quick_revision_notes=c.quick_revision_notes,
            syllabus_status=c.syllabus_status,  # type: ignore[arg-type]
            is_active=c.is_active,
            is_taught=c.id in taught_ids,
        )
        for c in concepts_raw
    ]
    materials = (
        list(
            db.scalars(
                select(LearningMaterial)
                .where(LearningMaterial.chapter_id.in_(chapter_ids))
                .order_by(LearningMaterial.created_at.desc())
            ).all()
        )
        if chapter_ids
        else []
    )
    return TeacherAcademicBundleOut(subjects=subjects, chapters=chapters, concepts=concepts, materials=materials)


def set_teacher_concept_status(
    db: Session,
    user: User,
    concept_id: uuid.UUID,
    payload: TeachingStatusUpdate,
) -> TeachingStatusOut:
    tp = _require_teacher_profile(db, user)
    concept = _get_or_404(db, Concept, concept_id, "Concept")
    chapter = _get_or_404(db, Chapter, concept.chapter_id, "Chapter")

    if chapter.subject_id not in _teacher_assigned_subject_ids(db, tp.id):
        raise HTTPException(status_code=403, detail="You are not assigned to this concept's subject.")

    progress = db.scalar(
        select(ConceptTeachingProgress).where(
            ConceptTeachingProgress.teacher_id == tp.id,
            ConceptTeachingProgress.class_id == payload.class_id,
            ConceptTeachingProgress.concept_id == concept.id,
        )
    )
    now = datetime.now(timezone.utc) if payload.is_completed else None
    if progress is None:
        progress = ConceptTeachingProgress(
            teacher_id=tp.id,
            class_id=payload.class_id,
            concept_id=concept.id,
            is_completed=payload.is_completed,
            completed_at=now,
            notes=payload.notes,
        )
        db.add(progress)
    else:
        progress.is_completed = payload.is_completed
        progress.completed_at = now
        progress.notes = payload.notes

    db.commit()
    db.refresh(progress)
    return TeachingStatusOut(
        concept_id=progress.concept_id,
        class_id=progress.class_id,
        is_completed=progress.is_completed,
        completed_at=progress.completed_at,
        notes=progress.notes,
    )


def create_material_teacher(db: Session, user: User, payload: LearningMaterialCreate) -> LearningMaterial:
    tp = _require_teacher_profile(db, user)
    chapter = _get_or_404(db, Chapter, payload.chapter_id, "Chapter")
    if not chapter.is_active:
        raise HTTPException(status_code=404, detail="Cannot upload learning materials to an inactive chapter.")
    if chapter.subject_id not in _teacher_assigned_subject_ids(db, tp.id):
        raise HTTPException(status_code=403, detail="Cannot upload learning materials for an unassigned subject.")
    if payload.concept_id:
        concept = _get_or_404(db, Concept, payload.concept_id, "Concept")
        if concept.chapter_id != chapter.id:
            raise HTTPException(status_code=400, detail="Concept does not belong to the selected chapter.")

    data = payload.model_dump()
    data["storage_path"] = validate_chapter_storage_path(chapter.id, data.get("storage_path"))
    obj = LearningMaterial(**data, uploaded_by=user.id)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def update_material_teacher(
    db: Session, user: User, material_id: uuid.UUID, payload: LearningMaterialUpdate
) -> LearningMaterial:
    tp = _require_teacher_profile(db, user)
    obj = _get_or_404(db, LearningMaterial, material_id, "LearningMaterial")
    chapter = _get_or_404(db, Chapter, obj.chapter_id, "Chapter")
    if chapter.subject_id not in _teacher_assigned_subject_ids(db, tp.id) or obj.uploaded_by != user.id:
        raise HTTPException(status_code=403, detail="You can only modify your own materials in assigned subjects.")
    updates = payload.model_dump(exclude_unset=True)
    if "storage_path" in updates:
        updates["storage_path"] = validate_chapter_storage_path(obj.chapter_id, updates["storage_path"])
    for k, v in updates.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


# ------------------------------------------------------------------------------
# Scoped Student Academic View (Day 2 Foundation for Day 3 Learn)
# ------------------------------------------------------------------------------
def _build_student_chapter_summary(
    ch: Chapter,
    scm: Optional[StudentChapterMastery],
    attempt_status_map: dict[uuid.UUID, str],
) -> StudentChapterProgressSummaryOut:
    latest_att_id = scm.latest_attempt_id if scm else None
    return StudentChapterProgressSummaryOut(
        id=ch.id,
        subject_id=ch.subject_id,
        chapter_number=ch.chapter_number,
        title=ch.title,
        glimpse=ch.glimpse,
        learning_objectives=ch.learning_objectives,
        unit_number=ch.unit_number,
        unit_name=ch.unit_name,
        unit_marks=ch.unit_marks,
        is_published=ch.is_published,
        is_active=ch.is_active,
        is_unlocked=bool(scm.is_unlocked) if scm else True,
        is_passed=bool(scm.is_passed) if scm else False,
        best_mastery_pct=float(scm.best_mastery_pct) if scm else 0.0,
        latest_mastery_pct=(
            float(scm.latest_mastery_pct)
            if (scm is not None and scm.latest_mastery_pct is not None)
            else None
        ),
        total_attempts=int(scm.total_attempts) if scm else 0,
        passing_threshold_pct=DEFAULT_PASSING_THRESHOLD_PCT,
        latest_attempt_id=latest_att_id,
        latest_attempt_status=(attempt_status_map.get(latest_att_id) if latest_att_id else None),
        first_unlocked_at=scm.first_unlocked_at if scm else None,
        passed_at=scm.passed_at if scm else None,
    )


def get_student_academic_bundle(db: Session, user: User) -> StudentAcademicBundleOut:
    student = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if student is None:
        return StudentAcademicBundleOut(subjects=[], chapters=[])

    subject_ids = list(
        db.scalars(
            select(StudentSubjectMapping.subject_id).where(
                StudentSubjectMapping.student_id == student.id,
                StudentSubjectMapping.is_active.is_(True),
            )
        ).all()
    )
    if not subject_ids:
        return StudentAcademicBundleOut(subjects=[], chapters=[])

    subjects = list(
        db.scalars(
            select(Subject)
            .where(Subject.id.in_(subject_ids), Subject.is_active.is_(True))
            .order_by(Subject.name.asc())
        ).all()
    )
    active_subject_ids = [s.id for s in subjects]
    mastery_map = ensure_all_student_progressions(db, student.id)

    chapters = (
        list(
            db.scalars(
                select(Chapter)
                .where(
                    Chapter.subject_id.in_(active_subject_ids),
                    Chapter.is_published.is_(True),
                    Chapter.is_active.is_(True),
                )
                .order_by(Chapter.chapter_number.asc())
            ).all()
        )
        if active_subject_ids
        else []
    )
    att_ids = [
        scm.latest_attempt_id
        for scm in mastery_map.values()
        if scm.latest_attempt_id is not None
    ]
    attempt_status_map = (
        dict(db.execute(select(TestAttempt.id, TestAttempt.status).where(TestAttempt.id.in_(att_ids))).all())
        if att_ids
        else {}
    )
    chapter_summaries = [
        _build_student_chapter_summary(ch, mastery_map.get(ch.id), attempt_status_map)
        for ch in chapters
    ]
    bundle = StudentAcademicBundleOut(subjects=subjects, chapters=chapter_summaries)
    db.commit()
    return bundle


def get_student_chapter_mastery_list(db: Session, user: User) -> List[StudentChapterProgressSummaryOut]:
    return get_student_academic_bundle(db, user).chapters


def _require_student_profile(db: Session, user: User) -> StudentProfile:
    student = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if student is None:
        raise HTTPException(status_code=403, detail="Student profile not linked to this account.")
    return student


def _verify_student_enrolled_in_subject(db: Session, student_id: uuid.UUID, subject_id: uuid.UUID) -> None:
    enrolled = db.scalar(
        select(StudentSubjectMapping).where(
            StudentSubjectMapping.student_id == student_id,
            StudentSubjectMapping.subject_id == subject_id,
            StudentSubjectMapping.is_active.is_(True),
        )
    )
    if enrolled is None:
        raise HTTPException(status_code=403, detail="You are not enrolled in this subject.")


def _serialize_student_materials(
    materials: List[LearningMaterial], settings: Settings
) -> List[StudentMaterialOut]:
    return [
        StudentMaterialOut(
            id=m.id,
            chapter_id=m.chapter_id,
            concept_id=m.concept_id,
            title=m.title,
            material_type=m.material_type,  # type: ignore[arg-type]
            storage_path=m.storage_path,
            signed_url=create_signed_material_url(m.storage_path, settings),
            content_body=m.content_body,
            created_at=m.created_at,
        )
        for m in materials
    ]


def get_student_chapter_detail(
    db: Session, user: User, chapter_id: uuid.UUID, settings: Settings
) -> StudentChapterDetailOut:
    student = _require_student_profile(db, user)
    chapter = _get_or_404(db, Chapter, chapter_id, "Chapter")
    if not chapter.is_published or not chapter.is_active:
        raise HTTPException(status_code=404, detail="Chapter is not published.")

    _verify_student_enrolled_in_subject(db, student.id, chapter.subject_id)
    subject = _get_or_404(db, Subject, chapter.subject_id, "Subject")
    if not subject.is_active:
        raise HTTPException(status_code=404, detail="Subject is archived.")
    scm = require_chapter_unlocked(db, student.id, chapter.id, settings.chapter_mastery_passing_pct)
    db.commit()
    attempt_status_map = (
        dict(db.execute(select(TestAttempt.id, TestAttempt.status).where(TestAttempt.id == scm.latest_attempt_id)).all())
        if scm.latest_attempt_id
        else {}
    )

    concepts = list(
        db.scalars(
            select(Concept)
            .where(
                Concept.chapter_id == chapter.id,
                Concept.is_active.is_(True),
                Concept.syllabus_status != "archived",
            )
            .order_by(Concept.order_index.asc())
        ).all()
    )
    materials = list(
        db.scalars(
            select(LearningMaterial)
            .where(LearningMaterial.chapter_id == chapter.id, LearningMaterial.is_published.is_(True))
            .order_by(LearningMaterial.created_at.desc())
        ).all()
    )

    return StudentChapterDetailOut(
        chapter=chapter,
        subject_name=subject.name,
        concepts=concepts,
        materials=_serialize_student_materials(materials, settings),
        mastery=_build_student_chapter_summary(chapter, scm, attempt_status_map),
    )


def get_student_concept_detail(
    db: Session, user: User, concept_id: uuid.UUID, settings: Settings
) -> StudentConceptDetailOut:
    student = _require_student_profile(db, user)
    concept = _get_or_404(db, Concept, concept_id, "Concept")
    if not concept.is_active or concept.syllabus_status == "archived":
        raise HTTPException(status_code=404, detail="Concept not found.")

    chapter = _get_or_404(db, Chapter, concept.chapter_id, "Chapter")
    if not chapter.is_published or not chapter.is_active:
        raise HTTPException(status_code=404, detail="Chapter is not published.")

    _verify_student_enrolled_in_subject(db, student.id, chapter.subject_id)
    subject = _get_or_404(db, Subject, chapter.subject_id, "Subject")
    if not subject.is_active:
        raise HTTPException(status_code=404, detail="Subject is archived.")
    require_chapter_unlocked(db, student.id, chapter.id, settings.chapter_mastery_passing_pct)

    ordered_ids = list(
        db.scalars(
            select(Concept.id)
            .where(
                Concept.chapter_id == chapter.id,
                Concept.is_active.is_(True),
                Concept.syllabus_status != "archived",
            )
            .order_by(Concept.order_index.asc())
        ).all()
    )
    idx = ordered_ids.index(concept.id)
    prev_id = ordered_ids[idx - 1] if idx > 0 else None
    next_id = ordered_ids[idx + 1] if idx + 1 < len(ordered_ids) else None

    materials = list(
        db.scalars(
            select(LearningMaterial)
            .where(
                LearningMaterial.chapter_id == chapter.id,
                LearningMaterial.concept_id == concept.id,
                LearningMaterial.is_published.is_(True),
            )
            .order_by(LearningMaterial.created_at.desc())
        ).all()
    )

    return StudentConceptDetailOut(
        concept=concept,
        chapter_id=chapter.id,
        chapter_number=chapter.chapter_number,
        chapter_title=chapter.title,
        subject_name=subject.name,
        previous_concept_id=prev_id,
        next_concept_id=next_id,
        materials=_serialize_student_materials(materials, settings),
    )


def get_student_material_access(
    db: Session, user: User, material_id: uuid.UUID, settings: Settings
) -> StudentMaterialOut:
    student = _require_student_profile(db, user)
    material = _get_or_404(db, LearningMaterial, material_id, "LearningMaterial")
    if not material.is_published:
        raise HTTPException(status_code=404, detail="Learning material is not published.")
    chapter = _get_or_404(db, Chapter, material.chapter_id, "Chapter")
    if not chapter.is_published or not chapter.is_active:
        raise HTTPException(status_code=404, detail="Chapter is not published.")
    _verify_student_enrolled_in_subject(db, student.id, chapter.subject_id)
    subject = _get_or_404(db, Subject, chapter.subject_id, "Subject")
    if not subject.is_active:
        raise HTTPException(status_code=404, detail="Subject is archived.")
    require_chapter_unlocked(db, student.id, chapter.id, settings.chapter_mastery_passing_pct)
    return _serialize_student_materials([material], settings)[0]


def verify_teacher_can_access_chapter(db: Session, user: User, chapter_id: uuid.UUID) -> Chapter:
    tp = _require_teacher_profile(db, user)
    chapter = _get_or_404(db, Chapter, chapter_id, "Chapter")
    if not chapter.is_active:
        raise HTTPException(status_code=404, detail="Cannot access or upload materials for an inactive chapter.")
    if chapter.subject_id not in _teacher_assigned_subject_ids(db, tp.id):
        raise HTTPException(status_code=403, detail="Cannot upload learning materials for an unassigned subject.")
    return chapter
