import uuid
from datetime import datetime, timezone
from typing import Iterable, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.analytics.service import recalculate_student_concept_performance
from app.automation.service import evaluate_teacher_interventions_for_student
from app.core.config import Settings
from app.models import (
    Chapter,
    Concept,
    ConceptPerformance,
    Question,
    QuestionOption,
    StudentAnswer,
    StudentChapterMastery,
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    TeacherProfile,
    TeacherStudentMapping,
    Test,
    TestAttempt,
    TestAttemptQuestion,
    TestQuestion,
    User,
)
from app.services.chapter_mastery_service import (
    DEFAULT_PASSING_THRESHOLD_PCT,
    ensure_all_student_progressions,
    is_chapter_mastery_assessment,
    recalculate_chapter_mastery_from_attempt,
    record_answer_outcomes_exposure,
    record_attempt_question_exposures,
    require_chapter_unlocked,
    select_chapter_assessment_questions,
)
from app.schemas.assessment import (
    AIQuestionGenerateIn,
    AIQuestionGenerateOut,
    AdminTestCreate,
    AnswerEvaluationOut,
    PracticeAnswerIn,
    PracticeFeedbackOut,
    QuestionCreate,
    QuestionOptionIn,
    QuestionOptionPublicOut,
    QuestionOptionStaffOut,
    QuestionPublicOut,
    QuestionSetBlueprintIn,
    QuestionSetDetailOut,
    QuestionStaffOut,
    QuestionUpdate,
    StudentTestSummaryOut,
    SubjectiveEvaluationIn,
    TeacherAttemptSummaryOut,
    TestAttemptReviewOut,
    TestAttemptStartOut,
    TestCreate,
    TestOut,
    TestQuestionIn,
    TestStatusUpdate,
    TestSubmitIn,
)
from app.services.gemini_service import AIQuestionGenerator, GeminiProviderError


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_aware_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _get_or_404(db: Session, model, entity_id: uuid.UUID, label: str):
    obj = db.get(model, entity_id)
    if obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{label} not found.")
    return obj


def _require_student(db: Session, user: User) -> StudentProfile:
    sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if sp is None:
        raise HTTPException(status_code=403, detail="Student profile not linked.")
    return sp


def _require_teacher(db: Session, user: User) -> TeacherProfile:
    tp = db.scalar(select(TeacherProfile).where(TeacherProfile.user_id == user.id))
    if tp is None:
        raise HTTPException(status_code=403, detail="Teacher profile not linked.")
    return tp


def _teacher_subject_ids(db: Session, teacher_id: uuid.UUID) -> List[uuid.UUID]:
    return list(
        db.scalars(
            select(TeacherStudentMapping.subject_id)
            .join(Subject, TeacherStudentMapping.subject_id == Subject.id)
            .where(
                TeacherStudentMapping.teacher_id == teacher_id,
                TeacherStudentMapping.is_active.is_(True),
                Subject.is_active.is_(True),
            )
            .distinct()
        ).all()
    )


def _student_subject_ids(db: Session, student_id: uuid.UUID) -> List[uuid.UUID]:
    return list(
        db.scalars(
            select(StudentSubjectMapping.subject_id)
            .join(Subject, StudentSubjectMapping.subject_id == Subject.id)
            .where(
                StudentSubjectMapping.student_id == student_id,
                StudentSubjectMapping.is_active.is_(True),
                Subject.is_active.is_(True),
            )
        ).all()
    )


def _serialize_staff_questions_batch(db: Session, questions: List[Question]) -> List[QuestionStaffOut]:
    if not questions:
        return []
    q_ids = [q.id for q in questions]
    concept_ids = list({q.concept_id for q in questions})

    opts_by_q: dict[uuid.UUID, List[QuestionOption]] = {qid: [] for qid in q_ids}
    for opt in db.scalars(
        select(QuestionOption)
        .where(QuestionOption.question_id.in_(q_ids))
        .order_by(QuestionOption.question_id.asc(), QuestionOption.order_index.asc())
    ).all():
        opts_by_q[opt.question_id].append(opt)

    meta_by_concept = {}
    if concept_ids:
        for c_id, s_id, s_name, ch_id, ch_title, c_title in db.execute(
            select(Concept.id, Subject.id, Subject.name, Chapter.id, Chapter.title, Concept.title)
            .join(Chapter, Concept.chapter_id == Chapter.id)
            .join(Subject, Chapter.subject_id == Subject.id)
            .where(Concept.id.in_(concept_ids))
        ).all():
            meta_by_concept[c_id] = (s_id, s_name, ch_id, ch_title, c_title)

    out: List[QuestionStaffOut] = []
    for q in questions:
        meta_row = meta_by_concept.get(q.concept_id)
        out.append(
            QuestionStaffOut(
                id=q.id,
                concept_id=q.concept_id,
                concept_title=meta_row[4] if meta_row else None,
                chapter_id=meta_row[2] if meta_row else None,
                chapter_title=meta_row[3] if meta_row else None,
                subject_id=meta_row[0] if meta_row else None,
                subject_name=meta_row[1] if meta_row else None,
                question_type=q.question_type,  # type: ignore[arg-type]
                difficulty=q.difficulty,  # type: ignore[arg-type]
                prompt=q.prompt,
                correct_answer=q.correct_answer,
                numeric_tolerance=float(q.numeric_tolerance) if q.numeric_tolerance is not None else None,
                explanation=q.explanation,
                marks=float(q.marks),
                is_active=q.is_active,
                options=[QuestionOptionStaffOut.model_validate(o) for o in opts_by_q.get(q.id, [])],
            )
        )
    return out


def _serialize_staff_question(db: Session, q: Question) -> QuestionStaffOut:
    return _serialize_staff_questions_batch(db, [q])[0]


def _serialize_public_questions_batch(
    db: Session,
    items: List[Tuple[Question, Optional[float]]],
) -> List[QuestionPublicOut]:
    if not items:
        return []
    q_ids = [q.id for q, _ in items]
    opts_by_q: dict[uuid.UUID, List[QuestionOption]] = {qid: [] for qid in q_ids}
    for opt in db.scalars(
        select(QuestionOption)
        .where(QuestionOption.question_id.in_(q_ids))
        .order_by(QuestionOption.question_id.asc(), QuestionOption.order_index.asc())
    ).all():
        opts_by_q[opt.question_id].append(opt)

    return [
        QuestionPublicOut(
            id=q.id,
            concept_id=q.concept_id,
            question_type=q.question_type,  # type: ignore[arg-type]
            difficulty=q.difficulty,  # type: ignore[arg-type]
            prompt=q.prompt,
            marks=float(override_marks if override_marks is not None else q.marks),
            options=[QuestionOptionPublicOut.model_validate(o) for o in opts_by_q.get(q.id, [])],
        )
        for q, override_marks in items
    ]


def _serialize_public_question(db: Session, q: Question, override_marks: Optional[float] = None) -> QuestionPublicOut:
    return _serialize_public_questions_batch(db, [(q, override_marks)])[0]


# ------------------------------------------------------------------------------
# Question Bank (Admin & Scoped Teacher)
# ------------------------------------------------------------------------------
def create_question(db: Session, payload: QuestionCreate, teacher_user: Optional[User] = None) -> QuestionStaffOut:
    concept = _get_or_404(db, Concept, payload.concept_id, "Concept")
    chapter = _get_or_404(db, Chapter, concept.chapter_id, "Chapter")

    if teacher_user is not None:
        tp = _require_teacher(db, teacher_user)
        if chapter.subject_id not in _teacher_subject_ids(db, tp.id):
            raise HTTPException(status_code=403, detail="Cannot create questions for an unassigned subject.")

    q = Question(
        concept_id=concept.id,
        question_type=payload.question_type,
        difficulty=payload.difficulty,
        prompt=payload.prompt.strip(),
        correct_answer=payload.correct_answer,
        numeric_tolerance=payload.numeric_tolerance,
        explanation=payload.explanation.strip(),
        marks=payload.marks,
        is_active=True,
    )
    db.add(q)
    db.flush()

    for opt in payload.options:
        db.add(
            QuestionOption(
                question_id=q.id,
                option_label=opt.option_label.strip(),
                option_text=opt.option_text.strip(),
                is_correct=opt.is_correct,
                order_index=opt.order_index,
            )
        )
    db.commit()
    db.refresh(q)
    return _serialize_staff_question(db, q)


def list_questions_admin(
    db: Session,
    concept_id: Optional[uuid.UUID] = None,
    chapter_id: Optional[uuid.UUID] = None,
    include_archived: bool = False,
    archived_only: bool = False,
) -> List[QuestionStaffOut]:
    stmt = select(Question).order_by(Question.is_active.desc(), Question.created_at.desc())
    if archived_only:
        stmt = stmt.where(Question.is_active.is_(False))
    elif not include_archived:
        stmt = stmt.where(Question.is_active.is_(True))
    if concept_id:
        stmt = stmt.where(Question.concept_id == concept_id)
    elif chapter_id:
        stmt = stmt.join(Concept, Question.concept_id == Concept.id).where(Concept.chapter_id == chapter_id)
    return _serialize_staff_questions_batch(db, list(db.scalars(stmt).all()))


def update_question_admin(
    db: Session, question_id: uuid.UUID, payload: QuestionUpdate
) -> QuestionStaffOut:
    q = _get_or_404(db, Question, question_id, "Question")
    if payload.is_active is not None:
        q.is_active = payload.is_active
    db.commit()
    db.refresh(q)
    return _serialize_staff_question(db, q)


def set_question_active_admin(
    db: Session, question_id: uuid.UUID, is_active: bool
) -> QuestionStaffOut:
    q = _get_or_404(db, Question, question_id, "Question")
    q.is_active = is_active
    db.commit()
    db.refresh(q)
    return _serialize_staff_question(db, q)


def generate_ai_questions_admin(
    db: Session,
    payload: AIQuestionGenerateIn,
    generator: AIQuestionGenerator,
) -> AIQuestionGenerateOut:
    """Admin-only AI question generator producing questions, options, and short solutions."""
    concept = _get_or_404(db, Concept, payload.concept_id, "Concept")
    chapter = _get_or_404(db, Chapter, concept.chapter_id, "Chapter")
    subject = _get_or_404(db, Subject, chapter.subject_id, "Subject")

    grounding_parts = [
        f"Concept: {concept.title}",
        f"Simple Explanation: {concept.simple_explanation[:600]}",
    ]
    if concept.quick_revision_notes:
        grounding_parts.append(f"Quick Notes: {concept.quick_revision_notes[:400]}")
    if concept.formulas_definitions:
        grounding_parts.append(f"Formulas/Definitions: {concept.formulas_definitions[:5]}")

    try:
        gen_res = generator.generate_questions(
            subject_name=subject.name,
            chapter_title=chapter.title,
            concept_title=concept.title,
            grounding_text="\n".join(grounding_parts),
            question_type=payload.question_type,
            difficulty=payload.difficulty,
            count=payload.count,
        )
    except GeminiProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    saved_items: List[QuestionStaffOut] = []
    for raw_q in gen_res.questions:
        prompt_text = str(raw_q.get("prompt") or "").strip()
        short_solution = str(raw_q.get("short_solution") or "").strip()
        marks_val = float(raw_q.get("marks") or (1.0 if payload.question_type == "mcq" else 2.0))
        if len(prompt_text) < 5:
            continue

        options_in: List[QuestionOptionIn] = []
        correct_answer: dict = {}
        if payload.question_type == "mcq":
            raw_opts = list(raw_q.get("options") or [])
            if len(raw_opts) < 2:
                continue
            has_correct = any(bool(o.get("is_correct")) for o in raw_opts)
            correct_assigned = False
            for idx, opt in enumerate(raw_opts[:4], start=1):
                label = str(opt.get("option_label") or chr(64 + idx)).strip()[:10]
                text = str(opt.get("option_text") or "").strip() or f"Option {label}"
                is_corr = bool(opt.get("is_correct"))
                if not has_correct and idx == 1:
                    is_corr = True
                if is_corr and correct_assigned:
                    is_corr = False
                if is_corr:
                    correct_assigned = True
                    correct_answer = {"option": label}
                options_in.append(
                    QuestionOptionIn(
                        option_label=label,
                        option_text=text,
                        is_correct=is_corr,
                        order_index=idx,
                    )
                )
        elif payload.question_type == "numerical":
            num_val = raw_q.get("numeric_answer")
            if num_val is None:
                continue
            correct_answer = {"value": float(num_val)}

        q_create = QuestionCreate(
            concept_id=concept.id,
            question_type=payload.question_type,
            difficulty=payload.difficulty,
            prompt=prompt_text,
            correct_answer=correct_answer,
            numeric_tolerance=0.01 if payload.question_type == "numerical" else None,
            explanation=short_solution or "Step-by-step solution provided by PERC AI Question Generator.",
            marks=max(0.5, marks_val),
            options=options_in,
        )
        if payload.save_to_bank:
            saved_items.append(create_question(db, q_create))
        else:
            now_dt = _utcnow()
            saved_items.append(
                QuestionStaffOut(
                    id=uuid.uuid4(),
                    concept_id=concept.id,
                    question_type=q_create.question_type,
                    difficulty=q_create.difficulty,
                    prompt=q_create.prompt,
                    correct_answer=q_create.correct_answer,
                    numeric_tolerance=q_create.numeric_tolerance,
                    explanation=q_create.explanation,
                    marks=q_create.marks,
                    is_active=True,
                    options=[
                        QuestionOptionStaffOut(
                            id=uuid.uuid4(),
                            option_label=o.option_label,
                            option_text=o.option_text,
                            order_index=o.order_index,
                            is_correct=o.is_correct,
                        )
                        for o in q_create.options
                    ],
                )
            )

    if not saved_items:
        raise HTTPException(
            status_code=502,
            detail="AI output did not produce valid questions for this type. Please retry.",
        )

    return AIQuestionGenerateOut(
        questions_generated=len(saved_items),
        questions_saved=len(saved_items) if payload.save_to_bank else 0,
        model=gen_res.model,
        token_usage=gen_res.token_usage,
        items=saved_items,
    )


def list_questions_teacher(
    db: Session,
    user: User,
    subject_id: Optional[uuid.UUID] = None,
    concept_id: Optional[uuid.UUID] = None,
) -> List[QuestionStaffOut]:
    tp = _require_teacher(db, user)
    assigned_subjects = _teacher_subject_ids(db, tp.id)
    if not assigned_subjects:
        return []
    if subject_id and subject_id not in assigned_subjects:
        raise HTTPException(status_code=403, detail="You are not assigned to this subject.")

    target_subjects = [subject_id] if subject_id else assigned_subjects
    stmt = (
        select(Question)
        .join(Concept, Question.concept_id == Concept.id)
        .join(Chapter, Concept.chapter_id == Chapter.id)
        .where(
            Question.is_active.is_(True),
            Concept.is_active.is_(True),
            Chapter.is_active.is_(True),
            Chapter.subject_id.in_(target_subjects),
        )
        .order_by(Question.created_at.desc())
    )
    if concept_id:
        stmt = stmt.where(Question.concept_id == concept_id)
    return _serialize_staff_questions_batch(db, list(db.scalars(stmt).all()))


# ------------------------------------------------------------------------------
# Shared Evaluation & Concept Telemetry
# ------------------------------------------------------------------------------
def _evaluate_single_answer(
    db: Session,
    question: Question,
    max_marks: float,
    selected_option_id: Optional[uuid.UUID],
    answer_text: Optional[str],
    preloaded_options: Optional[List[QuestionOption]] = None,
) -> Tuple[Optional[bool], float, str]:
    """Evaluate MCQ or numerical responses; subjective enters pending_review (None)."""
    if question.question_type == "mcq":
        if preloaded_options is not None:
            options = preloaded_options
        else:
            options = list(
                db.scalars(
                    select(QuestionOption)
                    .where(QuestionOption.question_id == question.id)
                    .order_by(QuestionOption.order_index.asc())
                ).all()
            )
        correct_opt = next((o for o in options if o.is_correct), None)
        correct_display = (
            f"{correct_opt.option_label}. {correct_opt.option_text}" if correct_opt else ""
        )
        if selected_option_id is None:
            return False, 0.0, correct_display

        chosen = next((o for o in options if o.id == selected_option_id), None)
        if chosen is None:
            raise HTTPException(
                status_code=400,
                detail=f"Selected option does not belong to question {question.id}.",
            )
        is_corr = bool(chosen.is_correct)
        return is_corr, (max_marks if is_corr else 0.0), correct_display

    if question.question_type == "numerical":
        expected = float(question.correct_answer.get("value", 0))
        tolerance = float(question.numeric_tolerance if question.numeric_tolerance is not None else 0.01)
        correct_display = str(int(expected)) if expected.is_integer() else str(expected)
        if answer_text is None or not answer_text.strip():
            return False, 0.0, correct_display
        try:
            student_val = float(answer_text.strip())
        except ValueError:
            return False, 0.0, correct_display
        is_corr = abs(student_val - expected) <= tolerance
        return is_corr, (max_marks if is_corr else 0.0), correct_display

    # Subjective
    rubric = question.correct_answer.get("rubric") or question.explanation or "Evaluated by teacher."
    return None, 0.0, str(rubric)


def _refresh_concept_performance(
    db: Session,
    student_id: uuid.UUID,
    concept_ids: Iterable[uuid.UUID],
    settings: Settings,
) -> None:
    recalculate_student_concept_performance(db, student_id, concept_ids, settings)
    db.flush()
    evaluate_teacher_interventions_for_student(db, student_id, settings)


# ------------------------------------------------------------------------------
# Student Practice Arena
# ------------------------------------------------------------------------------
def get_practice_questions(
    db: Session,
    user: User,
    concept_id: uuid.UUID,
    difficulty: Optional[str] = None,
) -> List[QuestionPublicOut]:
    student = _require_student(db, user)
    concept = _get_or_404(db, Concept, concept_id, "Concept")
    chapter = _get_or_404(db, Chapter, concept.chapter_id, "Chapter")
    if not chapter.is_published or not chapter.is_active:
        raise HTTPException(status_code=404, detail="Chapter is not published.")
    if chapter.subject_id not in _student_subject_ids(db, student.id):
        raise HTTPException(status_code=403, detail="You are not enrolled in this subject.")
    require_chapter_unlocked(db, student.id, chapter.id, DEFAULT_PASSING_THRESHOLD_PCT)

    stmt = select(Question).where(
        Question.concept_id == concept.id,
        Question.is_active.is_(True),
        Question.question_type.in_(["mcq", "numerical"]),
    )
    if difficulty in ("easy", "medium", "hard"):
        stmt = stmt.where(Question.difficulty == difficulty)

    questions = list(db.scalars(stmt.order_by(Question.difficulty.asc(), Question.created_at.asc())).all())
    return _serialize_public_questions_batch(db, [(q, None) for q in questions])


def submit_practice_answer(
    db: Session,
    user: User,
    payload: PracticeAnswerIn,
    settings: Settings,
) -> PracticeFeedbackOut:
    student = _require_student(db, user)
    question = _get_or_404(db, Question, payload.question_id, "Question")
    if not question.is_active:
        raise HTTPException(status_code=404, detail="Question is not active.")

    concept = _get_or_404(db, Concept, question.concept_id, "Concept")
    chapter = _get_or_404(db, Chapter, concept.chapter_id, "Chapter")
    if not chapter.is_published or not chapter.is_active:
        raise HTTPException(status_code=404, detail="Chapter is not published.")
    if chapter.subject_id not in _student_subject_ids(db, student.id):
        raise HTTPException(status_code=403, detail="You are not enrolled in this subject.")
    require_chapter_unlocked(db, student.id, chapter.id, settings.chapter_mastery_passing_pct)

    max_marks = float(question.marks)
    is_corr, awarded, correct_display = _evaluate_single_answer(
        db, question, max_marks, payload.selected_option_id, payload.answer_text
    )
    now = _utcnow()
    accuracy = 100.0 if is_corr else 0.0

    attempt = TestAttempt(
        test_id=None,
        student_id=student.id,
        attempt_mode="practice",
        started_at=now,
        submitted_at=now,
        total_score=awarded,
        max_score=max_marks,
        accuracy_pct=accuracy,
        status="evaluated" if is_corr is not None else "pending_review",
    )
    db.add(attempt)
    db.flush()

    db.add(
        StudentAnswer(
            attempt_id=attempt.id,
            student_id=student.id,
            question_id=question.id,
            selected_option_id=payload.selected_option_id,
            answer_text=payload.answer_text,
            is_correct=is_corr,
            marks_awarded=awarded,
            time_taken_seconds=payload.time_taken_seconds,
            answered_at=now,
        )
    )
    db.flush()
    record_answer_outcomes_exposure(
        db,
        attempt.id,
        student.id,
        [(question, concept.chapter_id, is_corr)],
        context="practice",
        increment_exposure=True,
    )
    _refresh_concept_performance(db, student.id, [concept.id], settings)
    db.commit()

    perf = db.scalar(
        select(ConceptPerformance).where(
            ConceptPerformance.student_id == student.id,
            ConceptPerformance.concept_id == concept.id,
        )
    )
    return PracticeFeedbackOut(
        attempt_id=attempt.id,
        question_id=question.id,
        is_correct=is_corr,
        marks_awarded=awarded,
        max_marks=max_marks,
        correct_answer_display=correct_display,
        explanation=question.explanation,
        concept_accuracy_pct=float(perf.accuracy_pct) if perf else None,
        concept_mastery_status=perf.mastery_status if perf else "insufficient_data",
    )


# ------------------------------------------------------------------------------
# Teacher Weekly Tests
# ------------------------------------------------------------------------------
def _serialize_test_out(db: Session, test: Test) -> TestOut:
    subj = db.get(Subject, test.subject_id)
    ch = db.get(Chapter, test.chapter_id) if test.chapter_id else None
    teacher_name = db.scalar(
        select(User.full_name)
        .join(TeacherProfile, TeacherProfile.user_id == User.id)
        .where(TeacherProfile.id == test.teacher_id)
    )
    q_count = db.scalar(select(func.count(TestQuestion.id)).where(TestQuestion.test_id == test.id)) or 0
    return TestOut(
        id=test.id,
        teacher_id=test.teacher_id,
        teacher_name=teacher_name,
        subject_id=test.subject_id,
        subject_name=subj.name if subj else None,
        chapter_id=test.chapter_id,
        chapter_title=ch.title if ch else None,
        title=test.title,
        test_type=test.test_type,  # type: ignore[arg-type]
        is_chapter_mastery=bool(test.is_chapter_mastery),
        passing_threshold_pct=float(test.passing_threshold_pct),
        total_marks=float(test.total_marks),
        duration_minutes=test.duration_minutes,
        scheduled_start=test.scheduled_start,
        scheduled_end=test.scheduled_end,
        status=test.status,  # type: ignore[arg-type]
        question_count=q_count,
    )


def _create_test_for_owner(db: Session, owner_teacher_id: uuid.UUID, payload: TestCreate) -> TestOut:
    is_ch_mastery = payload.test_type == "chapter_mastery" or bool(payload.is_chapter_mastery)
    if is_ch_mastery and payload.chapter_id is None:
        raise HTTPException(
            status_code=400,
            detail="chapter_id is required when creating a chapter mastery assessment.",
        )

    if payload.chapter_id:
        ch = _get_or_404(db, Chapter, payload.chapter_id, "Chapter")
        if ch.subject_id != payload.subject_id:
            raise HTTPException(status_code=400, detail="Chapter does not belong to the selected subject.")

    total_marks = 0.0
    for item in payload.questions:
        q = _get_or_404(db, Question, item.question_id, "Question")
        if not q.is_active:
            raise HTTPException(status_code=400, detail="Archived questions cannot be added to a new test.")
        concept = _get_or_404(db, Concept, q.concept_id, "Concept")
        ch = _get_or_404(db, Chapter, concept.chapter_id, "Chapter")
        if ch.subject_id != payload.subject_id:
            raise HTTPException(status_code=400, detail="All test questions must belong to the test subject.")
        total_marks += float(item.marks)

    test = Test(
        teacher_id=owner_teacher_id,
        subject_id=payload.subject_id,
        chapter_id=payload.chapter_id,
        title=payload.title.strip(),
        test_type=payload.test_type,
        is_chapter_mastery=is_ch_mastery,
        passing_threshold_pct=float(payload.passing_threshold_pct),
        total_marks=total_marks,
        duration_minutes=payload.duration_minutes,
        scheduled_start=payload.scheduled_start,
        scheduled_end=payload.scheduled_end,
        status=payload.status,
    )
    db.add(test)
    db.flush()

    for item in payload.questions:
        db.add(
            TestQuestion(
                test_id=test.id,
                question_id=item.question_id,
                order_index=item.order_index,
                marks=item.marks,
                question_role=item.question_role,
            )
        )
    db.commit()
    db.refresh(test)
    return _serialize_test_out(db, test)


def _select_blueprint_questions(db: Session, payload: QuestionSetBlueprintIn) -> List[TestQuestionIn]:
    """Select active questions balanced across concepts in progressive difficulty order."""
    subj = _get_or_404(db, Subject, payload.subject_id, "Subject")
    if not subj.is_active:
        raise HTTPException(status_code=400, detail="Cannot build a question paper set for an archived subject.")
    if payload.chapter_id:
        ch = _get_or_404(db, Chapter, payload.chapter_id, "Chapter")
        if ch.subject_id != payload.subject_id:
            raise HTTPException(status_code=400, detail="Chapter does not belong to the selected subject.")

    stmt = (
        select(Question, Chapter.chapter_number, Concept.order_index)
        .join(Concept, Question.concept_id == Concept.id)
        .join(Chapter, Concept.chapter_id == Chapter.id)
        .where(
            Question.is_active.is_(True),
            Concept.is_active.is_(True),
            Chapter.is_active.is_(True),
            Chapter.subject_id == payload.subject_id,
        )
        .order_by(Chapter.chapter_number.asc(), Concept.order_index.asc(), Question.created_at.asc())
    )
    if payload.chapter_id:
        stmt = stmt.where(Chapter.id == payload.chapter_id)
    if payload.concept_ids:
        stmt = stmt.where(Question.concept_id.in_(payload.concept_ids))

    candidates = [row[0] for row in db.execute(stmt).all()]
    requested_total = payload.easy_count + payload.medium_count + payload.hard_count
    if len(candidates) < requested_total:
        raise HTTPException(
            status_code=400,
            detail=f"Only {len(candidates)} active question(s) match this filter, fewer than the {requested_total} requested.",
        )

    def _round_robin_pick(pool: List[Question], need: int, used_ids: set[uuid.UUID]) -> List[Question]:
        if need <= 0:
            return []
        by_concept: dict[uuid.UUID, List[Question]] = {}
        for q in pool:
            if q.id not in used_ids:
                by_concept.setdefault(q.concept_id, []).append(q)
        picked: List[Question] = []
        concept_keys = list(by_concept.keys())
        while len(picked) < need and any(by_concept.values()):
            for cid in concept_keys:
                bucket = by_concept[cid]
                if bucket and len(picked) < need:
                    item = bucket.pop(0)
                    used_ids.add(item.id)
                    picked.append(item)
        return picked

    used: set[uuid.UUID] = set()
    picked_easy = _round_robin_pick([q for q in candidates if q.difficulty == "easy"], payload.easy_count, used)
    picked_medium = _round_robin_pick([q for q in candidates if q.difficulty == "medium"], payload.medium_count, used)
    picked_hard = _round_robin_pick([q for q in candidates if q.difficulty == "hard"], payload.hard_count, used)
    shortfalls: List[str] = []
    if len(picked_easy) < payload.easy_count:
        shortfalls.append(f"easy: requested {payload.easy_count}, available {len(picked_easy)}")
    if len(picked_medium) < payload.medium_count:
        shortfalls.append(f"medium: requested {payload.medium_count}, available {len(picked_medium)}")
    if len(picked_hard) < payload.hard_count:
        shortfalls.append(f"hard: requested {payload.hard_count}, available {len(picked_hard)}")
    if shortfalls:
        raise HTTPException(
            status_code=400,
            detail="Insufficient active questions for requested blueprint (" + "; ".join(shortfalls) + ").",
        )
    selected = [*picked_easy, *picked_medium, *picked_hard]

    diff_rank = {"easy": 0, "medium": 1, "hard": 2}
    selected.sort(key=lambda q: diff_rank.get(q.difficulty, 1))
    return [
        TestQuestionIn(
            question_id=q.id,
            order_index=idx,
            marks=float(q.marks),
            question_role="current_chapter",
        )
        for idx, q in enumerate(selected, start=1)
    ]


def _resolve_admin_test_owner(db: Session, subject_id: uuid.UUID, explicit_teacher_id: Optional[uuid.UUID]) -> uuid.UUID:
    if explicit_teacher_id is not None:
        tp = _get_or_404(db, TeacherProfile, explicit_teacher_id, "TeacherProfile")
        return tp.id
    mapped_teacher = db.scalar(
        select(TeacherStudentMapping.teacher_id)
        .where(TeacherStudentMapping.subject_id == subject_id, TeacherStudentMapping.is_active.is_(True))
        .limit(1)
    )
    if mapped_teacher is not None:
        return mapped_teacher
    any_teacher = db.scalar(select(TeacherProfile.id).limit(1))
    if any_teacher is not None:
        return any_teacher
    raise HTTPException(
        status_code=400,
        detail="At least one teacher account must exist before creating a question paper set.",
    )


def _build_question_set_detail(db: Session, test: Test) -> QuestionSetDetailOut:
    summary = _serialize_test_out(db, test)
    q_rows = db.scalars(
        select(Question)
        .join(TestQuestion, TestQuestion.question_id == Question.id)
        .where(TestQuestion.test_id == test.id)
        .order_by(TestQuestion.order_index.asc())
    ).all()
    return QuestionSetDetailOut(
        **summary.model_dump(),
        questions=[_serialize_staff_question(db, q) for q in q_rows],
    )


def create_test_admin(db: Session, payload: AdminTestCreate) -> TestOut:
    _get_or_404(db, Subject, payload.subject_id, "Subject")
    owner_id = _resolve_admin_test_owner(db, payload.subject_id, payload.teacher_id)
    return _create_test_for_owner(db, owner_id, payload)


def auto_assemble_test_admin(db: Session, payload: QuestionSetBlueprintIn) -> QuestionSetDetailOut:
    owner_id = _resolve_admin_test_owner(db, payload.subject_id, payload.teacher_id)
    q_specs = _select_blueprint_questions(db, payload)
    out = _create_test_for_owner(
        db,
        owner_id,
        TestCreate(
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            title=payload.title,
            test_type=payload.test_type,
            is_chapter_mastery=payload.is_chapter_mastery,
            passing_threshold_pct=payload.passing_threshold_pct,
            duration_minutes=payload.duration_minutes,
            status=payload.status,
            questions=q_specs,
        ),
    )
    return _build_question_set_detail(db, _get_or_404(db, Test, out.id, "Test"))


def list_tests_admin(
    db: Session,
    subject_id: Optional[uuid.UUID] = None,
    chapter_id: Optional[uuid.UUID] = None,
) -> List[TestOut]:
    stmt = select(Test).order_by(Test.created_at.desc())
    if subject_id:
        stmt = stmt.where(Test.subject_id == subject_id)
    if chapter_id:
        stmt = stmt.where(Test.chapter_id == chapter_id)
    return [_serialize_test_out(db, t) for t in db.scalars(stmt).all()]


def get_test_detail_admin(db: Session, test_id: uuid.UUID) -> QuestionSetDetailOut:
    return _build_question_set_detail(db, _get_or_404(db, Test, test_id, "Test"))


def update_test_status_admin(db: Session, test_id: uuid.UUID, payload: TestStatusUpdate) -> TestOut:
    test = _get_or_404(db, Test, test_id, "Test")
    test.status = payload.status
    db.commit()
    db.refresh(test)
    return _serialize_test_out(db, test)


def create_test_teacher(db: Session, user: User, payload: TestCreate) -> TestOut:
    tp = _require_teacher(db, user)
    if payload.subject_id not in _teacher_subject_ids(db, tp.id):
        raise HTTPException(status_code=403, detail="Cannot create tests for an unassigned subject.")
    return _create_test_for_owner(db, tp.id, payload)


def auto_assemble_test_teacher(db: Session, user: User, payload: QuestionSetBlueprintIn) -> QuestionSetDetailOut:
    tp = _require_teacher(db, user)
    if payload.subject_id not in _teacher_subject_ids(db, tp.id):
        raise HTTPException(status_code=403, detail="Cannot create tests for an unassigned subject.")
    q_specs = _select_blueprint_questions(db, payload)
    out = _create_test_for_owner(
        db,
        tp.id,
        TestCreate(
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            title=payload.title,
            test_type=payload.test_type,
            is_chapter_mastery=payload.is_chapter_mastery,
            passing_threshold_pct=payload.passing_threshold_pct,
            duration_minutes=payload.duration_minutes,
            status=payload.status,
            questions=q_specs,
        ),
    )
    return _build_question_set_detail(db, _get_or_404(db, Test, out.id, "Test"))


def list_tests_teacher(db: Session, user: User) -> List[TestOut]:
    tp = _require_teacher(db, user)
    rows = db.scalars(
        select(Test)
        .where(Test.teacher_id == tp.id)
        .order_by(Test.created_at.desc())
    ).all()
    return [_serialize_test_out(db, t) for t in rows]


def get_test_detail_teacher(db: Session, user: User, test_id: uuid.UUID) -> QuestionSetDetailOut:
    tp = _require_teacher(db, user)
    test = _get_or_404(db, Test, test_id, "Test")
    if test.teacher_id != tp.id:
        raise HTTPException(status_code=403, detail="You can only inspect your own question paper sets.")
    return _build_question_set_detail(db, test)


def update_test_status_teacher(db: Session, user: User, test_id: uuid.UUID, payload: TestStatusUpdate) -> TestOut:
    tp = _require_teacher(db, user)
    test = _get_or_404(db, Test, test_id, "Test")
    if test.teacher_id != tp.id:
        raise HTTPException(status_code=403, detail="You can only update your own question paper sets.")
    test.status = payload.status
    db.commit()
    db.refresh(test)
    return _serialize_test_out(db, test)


def list_test_attempts_teacher(
    db: Session, user: User, test_id: uuid.UUID
) -> List[TeacherAttemptSummaryOut]:
    tp = _require_teacher(db, user)
    test = _get_or_404(db, Test, test_id, "Test")
    if test.teacher_id != tp.id:
        raise HTTPException(status_code=403, detail="You can only view attempts for your own tests.")

    rows = db.execute(
        select(TestAttempt, StudentProfile, User)
        .join(StudentProfile, TestAttempt.student_id == StudentProfile.id)
        .join(User, StudentProfile.user_id == User.id)
        .where(TestAttempt.test_id == test.id)
        .order_by(TestAttempt.started_at.desc())
    ).all()

    results: List[TeacherAttemptSummaryOut] = []
    for att, sp, stu_user in rows:
        pending_subj = (
            db.scalar(
                select(func.count(StudentAnswer.id)).where(
                    StudentAnswer.attempt_id == att.id,
                    StudentAnswer.is_correct.is_(None),
                )
            )
            or 0
        )
        results.append(
            TeacherAttemptSummaryOut(
                attempt_id=att.id,
                test_id=test.id,
                student_id=sp.id,
                student_name=stu_user.full_name,
                status=att.status,
                total_score=float(att.total_score),
                max_score=float(att.max_score),
                accuracy_pct=float(att.accuracy_pct),
                submitted_at=att.submitted_at,
                pending_subjective_count=pending_subj,
            )
        )
    return results


def list_pending_grading_attempts_teacher(
    db: Session, user: User
) -> List[TeacherAttemptSummaryOut]:
    """
    Return all pending_review attempts (both weekly tests and dynamic chapter-mastery
    assessments where test_id is None) scoped strictly to the teacher's assigned
    (student_id, subject_id) pairs.
    """
    tp = _require_teacher(db, user)
    assigned_pairs = set(
        db.execute(
            select(TeacherStudentMapping.student_id, TeacherStudentMapping.subject_id)
            .join(Subject, TeacherStudentMapping.subject_id == Subject.id)
            .where(
                TeacherStudentMapping.teacher_id == tp.id,
                TeacherStudentMapping.is_active.is_(True),
                Subject.is_active.is_(True),
            )
        ).all()
    )
    if not assigned_pairs:
        return []

    assigned_student_ids = list({sid for sid, _ in assigned_pairs})
    rows = db.execute(
        select(TestAttempt, StudentProfile, User, Test, Chapter, Subject)
        .join(StudentProfile, TestAttempt.student_id == StudentProfile.id)
        .join(User, StudentProfile.user_id == User.id)
        .outerjoin(Test, TestAttempt.test_id == Test.id)
        .outerjoin(Chapter, (TestAttempt.chapter_id == Chapter.id) | (Test.chapter_id == Chapter.id))
        .outerjoin(Subject, (Chapter.subject_id == Subject.id) | (Test.subject_id == Subject.id))
        .where(
            TestAttempt.student_id.in_(assigned_student_ids),
            TestAttempt.status == "pending_review",
            TestAttempt.attempt_mode != "practice",
        )
        .order_by(TestAttempt.submitted_at.desc(), TestAttempt.started_at.desc())
    ).all()

    filtered = []
    seen_attempt_ids = set()
    for att, sp, stu_user, test, ch, subj in rows:
        if att.id in seen_attempt_ids:
            continue
        subj_id = test.subject_id if test is not None else (ch.subject_id if ch is not None else None)
        if subj_id is None or (sp.id, subj_id) not in assigned_pairs:
            continue
        seen_attempt_ids.add(att.id)
        filtered.append((att, sp, stu_user, test, ch, subj))

    if not filtered:
        return []

    att_ids = [att.id for att, *_ in filtered]
    pending_counts = dict(
        db.execute(
            select(StudentAnswer.attempt_id, func.count(StudentAnswer.id))
            .where(
                StudentAnswer.attempt_id.in_(att_ids),
                StudentAnswer.is_correct.is_(None),
            )
            .group_by(StudentAnswer.attempt_id)
        ).all()
    )

    return [
        TeacherAttemptSummaryOut(
            attempt_id=att.id,
            test_id=att.test_id,
            test_title=(
                test.title
                if test is not None
                else (
                    f"Ch {ch.chapter_number}: {ch.title} Mastery Assessment"
                    if ch is not None
                    else "Chapter Mastery Assessment"
                )
            ),
            chapter_id=att.chapter_id or (test.chapter_id if test is not None else None),
            chapter_title=ch.title if ch is not None else None,
            subject_name=subj.name if subj is not None else None,
            attempt_mode=att.attempt_mode,
            student_id=sp.id,
            student_name=stu_user.full_name,
            status=att.status,
            total_score=float(att.total_score),
            max_score=float(att.max_score),
            accuracy_pct=float(att.accuracy_pct),
            submitted_at=att.submitted_at,
            pending_subjective_count=int(pending_counts.get(att.id, 0)),
        )
        for att, sp, stu_user, test, ch, subj in filtered
    ]


def evaluate_subjective_attempt(
    db: Session,
    user: User,
    attempt_id: uuid.UUID,
    payload: SubjectiveEvaluationIn,
    settings: Settings,
) -> TestAttemptReviewOut:
    tp = _require_teacher(db, user)
    attempt = _get_or_404(db, TestAttempt, attempt_id, "TestAttempt")
    if attempt.attempt_mode == "practice":
        raise HTTPException(status_code=400, detail="Practice attempts do not require subjective grading.")
    if attempt.status == "in_progress":
        raise HTTPException(status_code=400, detail="Cannot evaluate an assessment before it is submitted.")

    test: Optional[Test] = db.get(Test, attempt.test_id) if attempt.test_id else None
    if test is not None:
        if test.teacher_id != tp.id:
            raise HTTPException(status_code=403, detail="You can only evaluate attempts for your own tests.")
    else:
        assign_stmt = select(TeacherStudentMapping.id).where(
            TeacherStudentMapping.teacher_id == tp.id,
            TeacherStudentMapping.student_id == attempt.student_id,
            TeacherStudentMapping.is_active.is_(True),
        )
        if attempt.chapter_id is not None:
            ch = db.get(Chapter, attempt.chapter_id)
            if ch is not None:
                assign_stmt = assign_stmt.where(TeacherStudentMapping.subject_id == ch.subject_id)
        assigned = db.scalar(assign_stmt)
        if assigned is None:
            raise HTTPException(status_code=403, detail="Student is not assigned to you for this subject.")

    snap_marks = {
        sq.question_id: float(sq.marks)
        for sq in db.scalars(
            select(TestAttemptQuestion).where(TestAttemptQuestion.attempt_id == attempt.id)
        ).all()
    }
    tq_marks = snap_marks or (
        {
            tq.question_id: float(tq.marks)
            for tq in db.scalars(select(TestQuestion).where(TestQuestion.test_id == test.id)).all()
        }
        if test is not None
        else {}
    )
    touched_concepts: List[uuid.UUID] = []
    newly_evaluated_outcomes = []

    for item in payload.grades:
        ans = db.scalar(
            select(StudentAnswer).where(
                StudentAnswer.attempt_id == attempt.id,
                StudentAnswer.question_id == item.question_id,
            )
        )
        if ans is None:
            raise HTTPException(status_code=404, detail=f"Answer for question {item.question_id} not found.")
        q = _get_or_404(db, Question, item.question_id, "Question")
        max_m = tq_marks.get(item.question_id, float(q.marks))
        if item.marks_awarded > max_m:
            raise HTTPException(status_code=400, detail=f"Marks awarded cannot exceed max marks ({max_m}).")

        was_pending = ans.is_correct is None
        ans.marks_awarded = item.marks_awarded
        ans.is_correct = item.is_correct
        ans.reviewed_by = tp.id
        ans.feedback_note = item.feedback_note
        touched_concepts.append(q.concept_id)
        if was_pending:
            con = db.get(Concept, q.concept_id)
            newly_evaluated_outcomes.append((q, con.chapter_id if con else None, item.is_correct))

    db.flush()
    if newly_evaluated_outcomes:
        record_answer_outcomes_exposure(
            db,
            attempt.id,
            attempt.student_id,
            newly_evaluated_outcomes,
            context="chapter_assessment" if attempt.attempt_mode == "chapter_mastery" else "weekly_test",
            increment_exposure=False,
        )
    all_answers = list(db.scalars(select(StudentAnswer).where(StudentAnswer.attempt_id == attempt.id)).all())
    total_score = sum(float(a.marks_awarded) for a in all_answers)
    evaluated_answers = [a for a in all_answers if a.is_correct is not None]
    correct_count = sum(1 for a in evaluated_answers if a.is_correct is True)
    pending_count = len(all_answers) - len(evaluated_answers)

    attempt.total_score = round(total_score, 2)
    attempt.accuracy_pct = round((correct_count / len(evaluated_answers)) * 100.0, 2) if evaluated_answers else 0.0
    attempt.status = "pending_review" if pending_count > 0 else "evaluated"

    mastery_info = recalculate_chapter_mastery_from_attempt(
        db, attempt, test=test, default_threshold_pct=settings.chapter_mastery_passing_pct
    )
    _refresh_concept_performance(db, attempt.student_id, touched_concepts, settings)
    db.commit()
    review_title = test.title if test else "Chapter Mastery Assessment"
    return _build_attempt_review(db, attempt, review_title, mastery_info=mastery_info)


# ------------------------------------------------------------------------------
# Student Weekly Tests & Chapter Mastery Assessments
# ------------------------------------------------------------------------------
def list_student_tests(db: Session, user: User) -> List[StudentTestSummaryOut]:
    student = _require_student(db, user)
    subject_ids = _student_subject_ids(db, student.id)
    if not subject_ids:
        return []

    mastery_map = ensure_all_student_progressions(db, student.id)
    db.commit()

    rows = db.execute(
        select(Test, Subject.name)
        .join(Subject, Test.subject_id == Subject.id)
        .where(
            Test.subject_id.in_(subject_ids),
            Test.status == "published",
            Subject.is_active.is_(True),
        )
        .order_by(Test.created_at.desc())
    ).all()

    chap_ids = {t.chapter_id for t, _ in rows if t.chapter_id is not None}
    chap_titles = (
        dict(db.execute(select(Chapter.id, Chapter.title).where(Chapter.id.in_(chap_ids))).all())
        if chap_ids
        else {}
    )

    results: List[StudentTestSummaryOut] = []
    for t, subj_name in rows:
        latest = db.scalar(
            select(TestAttempt)
            .where(TestAttempt.test_id == t.id, TestAttempt.student_id == student.id)
            .order_by(TestAttempt.started_at.desc())
            .limit(1)
        )
        scm = mastery_map.get(t.chapter_id) if t.chapter_id else None
        is_unlocked = bool(scm.is_unlocked) if (t.chapter_id and scm is not None) else True
        results.append(
            StudentTestSummaryOut(
                id=t.id,
                subject_id=t.subject_id,
                subject_name=subj_name,
                chapter_id=t.chapter_id,
                chapter_title=chap_titles.get(t.chapter_id) if t.chapter_id else None,
                title=t.title,
                test_type=t.test_type,  # type: ignore[arg-type]
                is_chapter_mastery=is_chapter_mastery_assessment(t),
                passing_threshold_pct=float(t.passing_threshold_pct),
                is_unlocked=is_unlocked,
                chapter_passed=bool(scm.is_passed) if scm is not None else None,
                best_mastery_pct=float(scm.best_mastery_pct) if scm is not None else None,
                total_marks=float(t.total_marks),
                duration_minutes=t.duration_minutes,
                latest_attempt_id=latest.id if latest else None,
                latest_attempt_status=latest.status if latest else None,
                latest_score=float(latest.total_score) if latest else None,
                latest_accuracy_pct=float(latest.accuracy_pct) if latest else None,
            )
        )
    return results


def _attempt_questions_from_snapshot(db: Session, attempt_id: uuid.UUID) -> List[Tuple[Question, float]]:
    snap_rows = db.execute(
        select(TestAttemptQuestion, Question)
        .join(Question, TestAttemptQuestion.question_id == Question.id)
        .where(TestAttemptQuestion.attempt_id == attempt_id)
        .order_by(TestAttemptQuestion.order_index.asc())
    ).all()
    return [(q, float(sq.marks)) for sq, q in snap_rows]


def start_weekly_test(
    db: Session,
    user: User,
    test_id: uuid.UUID,
    settings: Optional[Settings] = None,
) -> TestAttemptStartOut:
    student = _require_student(db, user)
    test = _get_or_404(db, Test, test_id, "Test")
    if test.status != "published":
        raise HTTPException(status_code=400, detail="This test is not currently published.")
    subj = _get_or_404(db, Subject, test.subject_id, "Subject")
    if not subj.is_active:
        raise HTTPException(status_code=400, detail="This subject has been archived and cannot accept new attempts.")
    if test.subject_id not in _student_subject_ids(db, student.id):
        raise HTTPException(status_code=403, detail="You are not enrolled in this test's subject.")

    threshold = float(test.passing_threshold_pct) if test.passing_threshold_pct else DEFAULT_PASSING_THRESHOLD_PCT
    if test.chapter_id is not None:
        require_chapter_unlocked(db, student.id, test.chapter_id, threshold)

    is_mastery = is_chapter_mastery_assessment(test)
    now = _utcnow()
    existing = db.scalar(
        select(TestAttempt).where(
            TestAttempt.test_id == test.id,
            TestAttempt.student_id == student.id,
            TestAttempt.status == "in_progress",
        )
    )

    if existing is None:
        if is_mastery and test.chapter_id is not None:
            selected_specs = select_chapter_assessment_questions(
                db,
                student.id,
                test.chapter_id,
                base_test_id=test.id,
            )
            max_marks = round(sum(m for _, m, _ in selected_specs), 2)
            attempt = TestAttempt(
                test_id=test.id,
                student_id=student.id,
                chapter_id=test.chapter_id,
                attempt_mode="chapter_mastery",
                started_at=now,
                max_score=max_marks,
                status="in_progress",
            )
            db.add(attempt)
            db.flush()
            for idx, (q, q_marks, q_role) in enumerate(selected_specs, start=1):
                db.add(
                    TestAttemptQuestion(
                        attempt_id=attempt.id,
                        question_id=q.id,
                        order_index=idx,
                        marks=q_marks,
                        question_role=q_role,
                    )
                )
        else:
            attempt = TestAttempt(
                test_id=test.id,
                student_id=student.id,
                chapter_id=test.chapter_id,
                attempt_mode="weekly_test",
                started_at=now,
                max_score=float(test.total_marks),
                status="in_progress",
            )
            db.add(attempt)
            db.flush()
            for tq in db.scalars(
                select(TestQuestion).where(TestQuestion.test_id == test.id).order_by(TestQuestion.order_index.asc())
            ).all():
                db.add(
                    TestAttemptQuestion(
                        attempt_id=attempt.id,
                        question_id=tq.question_id,
                        order_index=tq.order_index,
                        marks=float(tq.marks),
                        question_role=tq.question_role or "current_chapter",
                    )
                )
        record_attempt_question_exposures(
            db,
            attempt.id,
            student.id,
            context="chapter_assessment" if is_mastery else "weekly_test",
        )
        db.commit()
        db.refresh(attempt)
    else:
        attempt = existing

    elapsed = int((now - _as_aware_utc(attempt.started_at)).total_seconds())
    remaining = max(0, test.duration_minutes * 60 - elapsed)

    snap_list = list(
        db.scalars(
            select(TestAttemptQuestion)
            .where(TestAttemptQuestion.attempt_id == attempt.id)
            .order_by(TestAttemptQuestion.order_index.asc())
        ).all()
    )
    q_items = _attempt_questions_from_snapshot(db, attempt.id)
    if not q_items:
        tq_rows = db.execute(
            select(TestQuestion, Question)
            .join(Question, TestQuestion.question_id == Question.id)
            .where(TestQuestion.test_id == test.id)
            .order_by(TestQuestion.order_index.asc())
        ).all()
        q_items = [(q, float(tq.marks)) for tq, q in tq_rows]
        cur_q_cnt = sum(1 for tq, _ in tq_rows if (tq.question_role or "current_chapter") == "current_chapter")
        rev_q_cnt = sum(1 for tq, _ in tq_rows if tq.question_role == "revision")
    else:
        cur_q_cnt = sum(1 for s in snap_list if s.question_role == "current_chapter")
        rev_q_cnt = sum(1 for s in snap_list if s.question_role == "revision")

    attempt_num = (
        db.scalar(
            select(func.count(TestAttempt.id)).where(
                TestAttempt.student_id == student.id,
                TestAttempt.test_id == test.id,
            )
        )
        or 1
    )

    return TestAttemptStartOut(
        attempt_id=attempt.id,
        test_id=test.id,
        chapter_id=test.chapter_id,
        is_chapter_mastery=is_mastery,
        passing_threshold_pct=threshold,
        attempt_number=int(attempt_num),
        current_chapter_question_count=cur_q_cnt,
        revision_question_count=rev_q_cnt,
        title=test.title,
        duration_minutes=test.duration_minutes,
        total_marks=float(attempt.max_score),
        started_at=attempt.started_at,
        remaining_seconds=remaining,
        questions=_serialize_public_questions_batch(db, [(q, q_marks) for q, q_marks in q_items]),
    )


def start_chapter_assessment(
    db: Session,
    user: User,
    chapter_id: uuid.UUID,
    settings: Settings,
) -> TestAttemptStartOut:
    student = _require_student(db, user)
    chapter = _get_or_404(db, Chapter, chapter_id, "Chapter")
    if not chapter.is_published or not chapter.is_active:
        raise HTTPException(status_code=404, detail="Chapter is not published.")
    subj = _get_or_404(db, Subject, chapter.subject_id, "Subject")
    if not subj.is_active:
        raise HTTPException(status_code=400, detail="This subject has been archived.")
    if chapter.subject_id not in _student_subject_ids(db, student.id):
        raise HTTPException(status_code=403, detail="You are not enrolled in this subject.")

    threshold = float(settings.chapter_mastery_passing_pct)
    require_chapter_unlocked(db, student.id, chapter.id, threshold)

    existing = db.scalar(
        select(TestAttempt)
        .where(
            TestAttempt.student_id == student.id,
            TestAttempt.chapter_id == chapter.id,
            TestAttempt.attempt_mode == "chapter_mastery",
            TestAttempt.status == "in_progress",
        )
        .order_by(TestAttempt.started_at.desc())
        .limit(1)
    )
    if existing is not None:
        if existing.test_id is not None:
            return start_weekly_test(db, user, existing.test_id, settings)
        now = _utcnow()
        duration_mins = 20
        elapsed = int((now - _as_aware_utc(existing.started_at)).total_seconds())
        remaining = max(0, duration_mins * 60 - elapsed)
        q_items = _attempt_questions_from_snapshot(db, existing.id)
        snap_list = list(
            db.scalars(select(TestAttemptQuestion).where(TestAttemptQuestion.attempt_id == existing.id)).all()
        )
        attempt_num = (
            db.scalar(
                select(func.count(TestAttempt.id)).where(
                    TestAttempt.student_id == student.id,
                    TestAttempt.chapter_id == chapter.id,
                    TestAttempt.attempt_mode == "chapter_mastery",
                )
            )
            or 1
        )
        return TestAttemptStartOut(
            attempt_id=existing.id,
            test_id=None,
            chapter_id=chapter.id,
            is_chapter_mastery=True,
            passing_threshold_pct=threshold,
            attempt_number=int(attempt_num),
            current_chapter_question_count=sum(1 for s in snap_list if s.question_role == "current_chapter"),
            revision_question_count=sum(1 for s in snap_list if s.question_role == "revision"),
            title=f"Chapter {chapter.chapter_number}: {chapter.title} Mastery Assessment",
            duration_minutes=duration_mins,
            total_marks=float(existing.max_score),
            started_at=existing.started_at,
            remaining_seconds=remaining,
            questions=_serialize_public_questions_batch(db, [(q, q_marks) for q, q_marks in q_items]),
        )

    published_test = db.scalar(
        select(Test)
        .where(
            Test.chapter_id == chapter.id,
            Test.status == "published",
            (Test.test_type == "chapter_mastery") | (Test.is_chapter_mastery.is_(True)),
        )
        .order_by(Test.created_at.desc())
        .limit(1)
    )
    if published_test is not None:
        return start_weekly_test(db, user, published_test.id, settings)

    selected_specs = select_chapter_assessment_questions(
        db,
        student.id,
        chapter.id,
        desired_count=10,
    )
    now = _utcnow()
    duration_mins = 20
    max_marks = round(sum(m for _, m, _ in selected_specs), 2)
    attempt = TestAttempt(
        test_id=None,
        student_id=student.id,
        chapter_id=chapter.id,
        attempt_mode="chapter_mastery",
        started_at=now,
        max_score=max_marks,
        status="in_progress",
    )
    db.add(attempt)
    db.flush()
    for idx, (q, q_marks, q_role) in enumerate(selected_specs, start=1):
        db.add(
            TestAttemptQuestion(
                attempt_id=attempt.id,
                question_id=q.id,
                order_index=idx,
                marks=q_marks,
                question_role=q_role,
            )
        )
    record_attempt_question_exposures(db, attempt.id, student.id, context="chapter_assessment")
    db.commit()
    db.refresh(attempt)

    attempt_num = (
        db.scalar(
            select(func.count(TestAttempt.id)).where(
                TestAttempt.student_id == student.id,
                TestAttempt.chapter_id == chapter.id,
                TestAttempt.attempt_mode == "chapter_mastery",
            )
        )
        or 1
    )
    return TestAttemptStartOut(
        attempt_id=attempt.id,
        test_id=None,
        chapter_id=chapter.id,
        is_chapter_mastery=True,
        passing_threshold_pct=threshold,
        attempt_number=int(attempt_num),
        current_chapter_question_count=sum(1 for _, _, role in selected_specs if role == "current_chapter"),
        revision_question_count=sum(1 for _, _, role in selected_specs if role == "revision"),
        title=f"Chapter {chapter.chapter_number}: {chapter.title} Mastery Assessment",
        duration_minutes=duration_mins,
        total_marks=max_marks,
        started_at=attempt.started_at,
        remaining_seconds=duration_mins * 60,
        questions=_serialize_public_questions_batch(db, [(q, q_marks) for q, q_marks, _ in selected_specs]),
    )


def submit_weekly_test(
    db: Session,
    user: User,
    attempt_id: uuid.UUID,
    payload: TestSubmitIn,
    settings: Settings,
) -> TestAttemptReviewOut:
    student = _require_student(db, user)
    attempt = _get_or_404(db, TestAttempt, attempt_id, "TestAttempt")
    if attempt.student_id != student.id:
        raise HTTPException(status_code=403, detail="Cannot submit another student's attempt.")
    if attempt.status != "in_progress":
        raise HTTPException(status_code=409, detail="This test attempt has already been submitted.")
    if attempt.test_id is None and attempt.attempt_mode != "chapter_mastery":
        raise HTTPException(status_code=400, detail="Invalid weekly test attempt.")

    test: Optional[Test] = db.get(Test, attempt.test_id) if attempt.test_id else None
    snap_rows = list(
        db.scalars(
            select(TestAttemptQuestion)
            .where(TestAttemptQuestion.attempt_id == attempt.id)
            .order_by(TestAttemptQuestion.order_index.asc())
        ).all()
    )
    if snap_rows:
        q_specs = [(r.question_id, float(r.marks)) for r in snap_rows]
    elif test is not None:
        tq_rows = list(
            db.scalars(
                select(TestQuestion)
                .where(TestQuestion.test_id == test.id)
                .order_by(TestQuestion.order_index.asc())
            ).all()
        )
        q_specs = [(tq.question_id, float(tq.marks)) for tq in tq_rows]
    else:
        raise HTTPException(status_code=400, detail="Assessment questions missing for this attempt.")

    submitted_map = {ans.question_id: ans for ans in payload.answers}

    now = _utcnow()
    total_score = 0.0
    max_score_total = 0.0
    evaluated_count = 0
    correct_count = 0
    has_subjective_pending = False
    touched_concepts: List[uuid.UUID] = []
    answer_outcomes = []

    q_ids = [q_id for q_id, _ in q_specs]
    questions_by_id = {
        q.id: q for q in db.scalars(select(Question).where(Question.id.in_(q_ids))).all()
    }
    if len(questions_by_id) != len(set(q_ids)):
        raise HTTPException(status_code=404, detail="Question not found.")

    concept_ids = list({q.concept_id for q in questions_by_id.values()})
    concepts_by_id = (
        {c.id: c for c in db.scalars(select(Concept).where(Concept.id.in_(concept_ids))).all()}
        if concept_ids
        else {}
    )
    mcq_ids = [q.id for q in questions_by_id.values() if q.question_type == "mcq"]
    options_by_q: dict[uuid.UUID, List[QuestionOption]] = {qid: [] for qid in mcq_ids}
    if mcq_ids:
        for opt in db.scalars(
            select(QuestionOption)
            .where(QuestionOption.question_id.in_(mcq_ids))
            .order_by(QuestionOption.question_id.asc(), QuestionOption.order_index.asc())
        ).all():
            options_by_q[opt.question_id].append(opt)

    for q_id, q_marks in q_specs:
        max_score_total += q_marks
        q = questions_by_id[q_id]
        touched_concepts.append(q.concept_id)
        con = concepts_by_id.get(q.concept_id)
        sub = submitted_map.get(q_id)
        sel_opt = sub.selected_option_id if sub else None
        ans_txt = sub.answer_text if sub else None
        t_sec = sub.time_taken_seconds if sub else 0

        is_corr, awarded, _ = _evaluate_single_answer(
            db,
            q,
            q_marks,
            sel_opt,
            ans_txt,
            preloaded_options=options_by_q.get(q.id, []) if q.question_type == "mcq" else None,
        )
        total_score += awarded
        if is_corr is None:
            has_subjective_pending = True
        else:
            evaluated_count += 1
            if is_corr:
                correct_count += 1
        answer_outcomes.append((q, con.chapter_id if con else None, is_corr))

        db.add(
            StudentAnswer(
                attempt_id=attempt.id,
                student_id=student.id,
                question_id=q.id,
                selected_option_id=sel_opt,
                answer_text=ans_txt,
                is_correct=is_corr,
                marks_awarded=awarded,
                time_taken_seconds=t_sec,
                answered_at=now,
            )
        )

    attempt.submitted_at = now
    attempt.total_score = round(total_score, 2)
    attempt.max_score = round(max_score_total, 2)
    attempt.accuracy_pct = round((correct_count / evaluated_count) * 100.0, 2) if evaluated_count > 0 else 0.0
    attempt.status = "pending_review" if has_subjective_pending else "evaluated"

    db.flush()
    record_answer_outcomes_exposure(
        db,
        attempt.id,
        student.id,
        answer_outcomes,
        context="chapter_assessment" if attempt.attempt_mode == "chapter_mastery" else "weekly_test",
        increment_exposure=False,
    )
    mastery_info = recalculate_chapter_mastery_from_attempt(
        db,
        attempt,
        test=test,
        default_threshold_pct=settings.chapter_mastery_passing_pct,
    )
    _refresh_concept_performance(db, student.id, touched_concepts, settings)
    db.commit()

    review_title = test.title if test else "Chapter Mastery Assessment"
    if test is None and attempt.chapter_id is not None:
        ch = db.get(Chapter, attempt.chapter_id)
        if ch:
            review_title = f"Chapter {ch.chapter_number}: {ch.title} Mastery Assessment"
    return _build_attempt_review(db, attempt, review_title, mastery_info=mastery_info)


def get_student_attempt_review(
    db: Session, user: User, attempt_id: uuid.UUID
) -> TestAttemptReviewOut:
    student = _require_student(db, user)
    attempt = _get_or_404(db, TestAttempt, attempt_id, "TestAttempt")
    if attempt.student_id != student.id:
        raise HTTPException(status_code=403, detail="Cannot view another student's attempt.")
    if attempt.status == "in_progress":
        raise HTTPException(status_code=400, detail="Submit the attempt before viewing evaluation results.")
    title = "Practice Attempt"
    if attempt.test_id:
        test = db.get(Test, attempt.test_id)
        if test:
            title = test.title
    elif attempt.chapter_id:
        ch = db.get(Chapter, attempt.chapter_id)
        if ch:
            title = f"Chapter {ch.chapter_number}: {ch.title} Mastery Assessment"
    return _build_attempt_review(db, attempt, title)


def _build_attempt_review(
    db: Session,
    attempt: TestAttempt,
    title: str,
    mastery_info: Optional[dict] = None,
) -> TestAttemptReviewOut:
    rows = db.execute(
        select(StudentAnswer, Question)
        .join(Question, StudentAnswer.question_id == Question.id)
        .where(StudentAnswer.attempt_id == attempt.id)
        .order_by(StudentAnswer.answered_at.asc())
    ).all()

    test: Optional[Test] = db.get(Test, attempt.test_id) if attempt.test_id else None
    snap_rows = list(
        db.scalars(select(TestAttemptQuestion).where(TestAttemptQuestion.attempt_id == attempt.id)).all()
    )
    if snap_rows:
        tq_marks = {sq.question_id: float(sq.marks) for sq in snap_rows}
        tq_roles = {sq.question_id: sq.question_role for sq in snap_rows}
    elif attempt.test_id:
        tq_list = list(db.scalars(select(TestQuestion).where(TestQuestion.test_id == attempt.test_id)).all())
        tq_marks = {tq.question_id: float(tq.marks) for tq in tq_list}
        tq_roles = {tq.question_id: tq.question_role for tq in tq_list}
    else:
        tq_marks = {}
        tq_roles = {}

    mcq_ids = [q.id for _, q in rows if q.question_type == "mcq"]
    correct_opt_by_q: dict[uuid.UUID, QuestionOption] = {}
    if mcq_ids:
        for opt in db.scalars(
            select(QuestionOption).where(
                QuestionOption.question_id.in_(mcq_ids),
                QuestionOption.is_correct.is_(True),
            )
        ).all():
            correct_opt_by_q[opt.question_id] = opt

    answer_outs: List[AnswerEvaluationOut] = []
    for ans, q in rows:
        max_m = tq_marks.get(q.id, float(q.marks))
        q_role = tq_roles.get(q.id, "current_chapter")
        if q.question_type == "mcq":
            corr_opt = correct_opt_by_q.get(q.id)
            corr_disp = f"{corr_opt.option_label}. {corr_opt.option_text}" if corr_opt else ""
        elif q.question_type == "numerical":
            val = float(q.correct_answer.get("value", 0))
            corr_disp = str(int(val)) if val.is_integer() else str(val)
        else:
            corr_disp = str(q.correct_answer.get("rubric") or q.explanation or "")

        answer_outs.append(
            AnswerEvaluationOut(
                question_id=q.id,
                prompt=q.prompt,
                question_type=q.question_type,  # type: ignore[arg-type]
                question_role=q_role,  # type: ignore[arg-type]
                selected_option_id=ans.selected_option_id,
                answer_text=ans.answer_text,
                is_correct=ans.is_correct,
                marks_awarded=float(ans.marks_awarded),
                max_marks=max_m,
                correct_answer_display=corr_disp,
                explanation=q.explanation,
                feedback_note=ans.feedback_note,
            )
        )

    is_mastery = is_chapter_mastery_assessment(test, attempt)
    chapter_id = attempt.chapter_id or (test.chapter_id if test else None)
    threshold = (
        float(mastery_info["passing_threshold_pct"])
        if mastery_info
        else (float(test.passing_threshold_pct) if (test and test.passing_threshold_pct) else DEFAULT_PASSING_THRESHOLD_PCT)
    )
    next_unlocked = bool(mastery_info["next_chapter_unlocked"]) if mastery_info else False
    next_id = mastery_info["next_chapter_id"] if mastery_info else None
    next_title = mastery_info["next_chapter_title"] if mastery_info else None
    if mastery_info is None and is_mastery and attempt.chapter_passed and chapter_id is not None:
        ch = db.get(Chapter, chapter_id)
        if ch is not None:
            next_ch = db.scalar(
                select(Chapter)
                .where(
                    Chapter.subject_id == ch.subject_id,
                    Chapter.is_published.is_(True),
                    Chapter.is_active.is_(True),
                    Chapter.chapter_number > ch.chapter_number,
                )
                .order_by(Chapter.chapter_number.asc())
                .limit(1)
            )
            if next_ch is not None:
                next_scm = db.scalar(
                    select(StudentChapterMastery).where(
                        StudentChapterMastery.student_id == attempt.student_id,
                        StudentChapterMastery.chapter_id == next_ch.id,
                    )
                )
                if next_scm and next_scm.is_unlocked:
                    next_unlocked = True
                    next_id = next_ch.id
                    next_title = next_ch.title

    cur_q_count = sum(1 for a in answer_outs if a.question_role == "current_chapter")
    rev_q_count = sum(1 for a in answer_outs if a.question_role == "revision")
    cur_score = round(sum(a.marks_awarded for a in answer_outs if a.question_role == "current_chapter"), 2)
    cur_max = round(sum(a.max_marks for a in answer_outs if a.question_role == "current_chapter"), 2)

    return TestAttemptReviewOut(
        attempt_id=attempt.id,
        test_id=attempt.test_id,
        chapter_id=chapter_id,
        is_chapter_mastery=is_mastery,
        passing_threshold_pct=threshold,
        chapter_mastery_pct=(
            float(attempt.chapter_mastery_pct) if attempt.chapter_mastery_pct is not None else None
        ),
        chapter_passed=attempt.chapter_passed,
        next_chapter_unlocked=next_unlocked,
        next_chapter_id=next_id,
        next_chapter_title=next_title,
        current_chapter_question_count=cur_q_count,
        revision_question_count=rev_q_count,
        current_chapter_score=cur_score,
        current_chapter_max_score=cur_max,
        revision_score=float(attempt.revision_score or 0.0),
        revision_max_score=float(attempt.revision_max_score or 0.0),
        title=title,
        status=attempt.status,
        started_at=attempt.started_at,
        submitted_at=attempt.submitted_at,
        total_score=float(attempt.total_score),
        max_score=float(attempt.max_score),
        accuracy_pct=float(attempt.accuracy_pct),
        answers=answer_outs,
    )
