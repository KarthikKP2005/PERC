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
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    TeacherProfile,
    TeacherStudentMapping,
    Test,
    TestAttempt,
    TestQuestion,
    User,
)
from app.schemas.assessment import (
    AIQuestionGenerateIn,
    AIQuestionGenerateOut,
    AnswerEvaluationOut,
    PracticeAnswerIn,
    PracticeFeedbackOut,
    QuestionCreate,
    QuestionOptionIn,
    QuestionOptionPublicOut,
    QuestionOptionStaffOut,
    QuestionPublicOut,
    QuestionStaffOut,
    StudentTestSummaryOut,
    SubjectiveEvaluationIn,
    TeacherAttemptSummaryOut,
    TestAttemptReviewOut,
    TestAttemptStartOut,
    TestCreate,
    TestOut,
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
            .where(
                TeacherStudentMapping.teacher_id == teacher_id,
                TeacherStudentMapping.is_active.is_(True),
            )
            .distinct()
        ).all()
    )


def _student_subject_ids(db: Session, student_id: uuid.UUID) -> List[uuid.UUID]:
    return list(
        db.scalars(
            select(StudentSubjectMapping.subject_id).where(
                StudentSubjectMapping.student_id == student_id,
                StudentSubjectMapping.is_active.is_(True),
            )
        ).all()
    )


def _serialize_staff_question(db: Session, q: Question) -> QuestionStaffOut:
    opts = list(
        db.scalars(
            select(QuestionOption)
            .where(QuestionOption.question_id == q.id)
            .order_by(QuestionOption.order_index.asc())
        ).all()
    )
    subj_row = db.execute(
        select(Subject.id, Subject.name)
        .join(Chapter, Chapter.subject_id == Subject.id)
        .join(Concept, Concept.chapter_id == Chapter.id)
        .where(Concept.id == q.concept_id)
    ).first()
    return QuestionStaffOut(
        id=q.id,
        concept_id=q.concept_id,
        subject_id=subj_row[0] if subj_row else None,
        subject_name=subj_row[1] if subj_row else None,
        question_type=q.question_type,  # type: ignore[arg-type]
        difficulty=q.difficulty,  # type: ignore[arg-type]
        prompt=q.prompt,
        correct_answer=q.correct_answer,
        numeric_tolerance=float(q.numeric_tolerance) if q.numeric_tolerance is not None else None,
        explanation=q.explanation,
        marks=float(q.marks),
        is_active=q.is_active,
        options=[QuestionOptionStaffOut.model_validate(o) for o in opts],
    )


def _serialize_public_question(db: Session, q: Question, override_marks: Optional[float] = None) -> QuestionPublicOut:
    opts = list(
        db.scalars(
            select(QuestionOption)
            .where(QuestionOption.question_id == q.id)
            .order_by(QuestionOption.order_index.asc())
        ).all()
    )
    return QuestionPublicOut(
        id=q.id,
        concept_id=q.concept_id,
        question_type=q.question_type,  # type: ignore[arg-type]
        difficulty=q.difficulty,  # type: ignore[arg-type]
        prompt=q.prompt,
        marks=float(override_marks if override_marks is not None else q.marks),
        options=[QuestionOptionPublicOut.model_validate(o) for o in opts],
    )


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
) -> List[QuestionStaffOut]:
    stmt = select(Question).where(Question.is_active.is_(True)).order_by(Question.created_at.desc())
    if concept_id:
        stmt = stmt.where(Question.concept_id == concept_id)
    elif chapter_id:
        stmt = stmt.join(Concept, Question.concept_id == Concept.id).where(Concept.chapter_id == chapter_id)
    return [_serialize_staff_question(db, q) for q in db.scalars(stmt).all()]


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
    return [_serialize_staff_question(db, q) for q in db.scalars(stmt).all()]


# ------------------------------------------------------------------------------
# Shared Evaluation & Concept Telemetry
# ------------------------------------------------------------------------------
def _evaluate_single_answer(
    db: Session,
    question: Question,
    max_marks: float,
    selected_option_id: Optional[uuid.UUID],
    answer_text: Optional[str],
) -> Tuple[Optional[bool], float, str]:
    """Evaluate MCQ or numerical responses; subjective enters pending_review (None)."""
    if question.question_type == "mcq":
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

    stmt = select(Question).where(
        Question.concept_id == concept.id,
        Question.is_active.is_(True),
        Question.question_type.in_(["mcq", "numerical"]),
    )
    if difficulty in ("easy", "medium", "hard"):
        stmt = stmt.where(Question.difficulty == difficulty)

    questions = list(db.scalars(stmt.order_by(Question.difficulty.asc(), Question.created_at.asc())).all())
    return [_serialize_public_question(db, q) for q in questions]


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
def create_test_teacher(db: Session, user: User, payload: TestCreate) -> TestOut:
    tp = _require_teacher(db, user)
    if payload.subject_id not in _teacher_subject_ids(db, tp.id):
        raise HTTPException(status_code=403, detail="Cannot create tests for an unassigned subject.")

    if payload.chapter_id:
        ch = _get_or_404(db, Chapter, payload.chapter_id, "Chapter")
        if ch.subject_id != payload.subject_id:
            raise HTTPException(status_code=400, detail="Chapter does not belong to the selected subject.")

    total_marks = 0.0
    for item in payload.questions:
        q = _get_or_404(db, Question, item.question_id, "Question")
        concept = _get_or_404(db, Concept, q.concept_id, "Concept")
        ch = _get_or_404(db, Chapter, concept.chapter_id, "Chapter")
        if ch.subject_id != payload.subject_id:
            raise HTTPException(status_code=400, detail="All test questions must belong to the test subject.")
        total_marks += float(item.marks)

    test = Test(
        teacher_id=tp.id,
        subject_id=payload.subject_id,
        chapter_id=payload.chapter_id,
        title=payload.title.strip(),
        test_type=payload.test_type,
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
            )
        )
    db.commit()
    db.refresh(test)
    subj = _get_or_404(db, Subject, test.subject_id, "Subject")
    return TestOut(
        id=test.id,
        teacher_id=test.teacher_id,
        subject_id=test.subject_id,
        subject_name=subj.name,
        chapter_id=test.chapter_id,
        title=test.title,
        test_type=test.test_type,  # type: ignore[arg-type]
        total_marks=float(test.total_marks),
        duration_minutes=test.duration_minutes,
        scheduled_start=test.scheduled_start,
        scheduled_end=test.scheduled_end,
        status=test.status,  # type: ignore[arg-type]
        question_count=len(payload.questions),
    )


def list_tests_teacher(db: Session, user: User) -> List[TestOut]:
    tp = _require_teacher(db, user)
    rows = db.execute(
        select(Test, Subject.name)
        .join(Subject, Test.subject_id == Subject.id)
        .where(Test.teacher_id == tp.id)
        .order_by(Test.created_at.desc())
    ).all()
    results: List[TestOut] = []
    for t, subj_name in rows:
        q_count = db.scalar(select(func.count(TestQuestion.id)).where(TestQuestion.test_id == t.id)) or 0
        results.append(
            TestOut(
                id=t.id,
                teacher_id=t.teacher_id,
                subject_id=t.subject_id,
                subject_name=subj_name,
                chapter_id=t.chapter_id,
                title=t.title,
                test_type=t.test_type,  # type: ignore[arg-type]
                total_marks=float(t.total_marks),
                duration_minutes=t.duration_minutes,
                scheduled_start=t.scheduled_start,
                scheduled_end=t.scheduled_end,
                status=t.status,  # type: ignore[arg-type]
                question_count=q_count,
            )
        )
    return results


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


def evaluate_subjective_attempt(
    db: Session,
    user: User,
    attempt_id: uuid.UUID,
    payload: SubjectiveEvaluationIn,
    settings: Settings,
) -> TestAttemptReviewOut:
    tp = _require_teacher(db, user)
    attempt = _get_or_404(db, TestAttempt, attempt_id, "TestAttempt")
    if attempt.test_id is None:
        raise HTTPException(status_code=400, detail="Practice attempts do not require subjective grading.")
    test = _get_or_404(db, Test, attempt.test_id, "Test")
    if test.teacher_id != tp.id:
        raise HTTPException(status_code=403, detail="You can only evaluate attempts for your own tests.")

    tq_marks = {
        tq.question_id: float(tq.marks)
        for tq in db.scalars(select(TestQuestion).where(TestQuestion.test_id == test.id)).all()
    }
    touched_concepts: List[uuid.UUID] = []

    for item in payload.grades:
        ans = db.scalar(
            select(StudentAnswer).where(
                StudentAnswer.attempt_id == attempt.id,
                StudentAnswer.question_id == item.question_id,
            )
        )
        if ans is None:
            raise HTTPException(status_code=404, detail=f"Answer for question {item.question_id} not found.")
        max_m = tq_marks.get(item.question_id, 1.0)
        if item.marks_awarded > max_m:
            raise HTTPException(status_code=400, detail=f"Marks awarded cannot exceed max marks ({max_m}).")

        ans.marks_awarded = item.marks_awarded
        ans.is_correct = item.is_correct
        ans.reviewed_by = tp.id
        ans.feedback_note = item.feedback_note
        q = _get_or_404(db, Question, item.question_id, "Question")
        touched_concepts.append(q.concept_id)

    db.flush()
    all_answers = list(db.scalars(select(StudentAnswer).where(StudentAnswer.attempt_id == attempt.id)).all())
    total_score = sum(float(a.marks_awarded) for a in all_answers)
    evaluated_answers = [a for a in all_answers if a.is_correct is not None]
    correct_count = sum(1 for a in evaluated_answers if a.is_correct is True)
    pending_count = len(all_answers) - len(evaluated_answers)

    attempt.total_score = round(total_score, 2)
    attempt.accuracy_pct = round((correct_count / len(evaluated_answers)) * 100.0, 2) if evaluated_answers else 0.0
    attempt.status = "pending_review" if pending_count > 0 else "evaluated"

    _refresh_concept_performance(db, attempt.student_id, touched_concepts, settings)
    db.commit()
    return _build_attempt_review(db, attempt, test.title)


# ------------------------------------------------------------------------------
# Student Weekly Tests
# ------------------------------------------------------------------------------
def list_student_tests(db: Session, user: User) -> List[StudentTestSummaryOut]:
    student = _require_student(db, user)
    subject_ids = _student_subject_ids(db, student.id)
    if not subject_ids:
        return []

    rows = db.execute(
        select(Test, Subject.name)
        .join(Subject, Test.subject_id == Subject.id)
        .where(Test.subject_id.in_(subject_ids), Test.status == "published")
        .order_by(Test.created_at.desc())
    ).all()

    results: List[StudentTestSummaryOut] = []
    for t, subj_name in rows:
        latest = db.scalar(
            select(TestAttempt)
            .where(TestAttempt.test_id == t.id, TestAttempt.student_id == student.id)
            .order_by(TestAttempt.started_at.desc())
            .limit(1)
        )
        results.append(
            StudentTestSummaryOut(
                id=t.id,
                subject_id=t.subject_id,
                subject_name=subj_name,
                chapter_id=t.chapter_id,
                title=t.title,
                test_type=t.test_type,  # type: ignore[arg-type]
                total_marks=float(t.total_marks),
                duration_minutes=t.duration_minutes,
                latest_attempt_id=latest.id if latest else None,
                latest_attempt_status=latest.status if latest else None,
                latest_score=float(latest.total_score) if latest else None,
                latest_accuracy_pct=float(latest.accuracy_pct) if latest else None,
            )
        )
    return results


def start_weekly_test(db: Session, user: User, test_id: uuid.UUID) -> TestAttemptStartOut:
    student = _require_student(db, user)
    test = _get_or_404(db, Test, test_id, "Test")
    if test.status != "published":
        raise HTTPException(status_code=400, detail="This test is not currently published.")
    if test.subject_id not in _student_subject_ids(db, student.id):
        raise HTTPException(status_code=403, detail="You are not enrolled in this test's subject.")

    now = _utcnow()
    existing = db.scalar(
        select(TestAttempt).where(
            TestAttempt.test_id == test.id,
            TestAttempt.student_id == student.id,
            TestAttempt.status == "in_progress",
        )
    )

    if existing is None:
        attempt = TestAttempt(
            test_id=test.id,
            student_id=student.id,
            attempt_mode="weekly_test",
            started_at=now,
            max_score=float(test.total_marks),
            status="in_progress",
        )
        db.add(attempt)
        db.commit()
        db.refresh(attempt)
    else:
        attempt = existing

    elapsed = int((now - _as_aware_utc(attempt.started_at)).total_seconds())
    remaining = max(0, test.duration_minutes * 60 - elapsed)

    tq_rows = db.execute(
        select(TestQuestion, Question)
        .join(Question, TestQuestion.question_id == Question.id)
        .where(TestQuestion.test_id == test.id)
        .order_by(TestQuestion.order_index.asc())
    ).all()

    questions = [_serialize_public_question(db, q, float(tq.marks)) for tq, q in tq_rows]
    return TestAttemptStartOut(
        attempt_id=attempt.id,
        test_id=test.id,
        title=test.title,
        duration_minutes=test.duration_minutes,
        total_marks=float(test.total_marks),
        started_at=attempt.started_at,
        remaining_seconds=remaining,
        questions=questions,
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
    if attempt.test_id is None:
        raise HTTPException(status_code=400, detail="Invalid weekly test attempt.")

    test = _get_or_404(db, Test, attempt.test_id, "Test")
    tq_rows = list(
        db.scalars(select(TestQuestion).where(TestQuestion.test_id == test.id).order_by(TestQuestion.order_index.asc())).all()
    )
    tq_map = {tq.question_id: float(tq.marks) for tq in tq_rows}
    submitted_map = {ans.question_id: ans for ans in payload.answers}

    now = _utcnow()
    total_score = 0.0
    evaluated_count = 0
    correct_count = 0
    has_subjective_pending = False
    touched_concepts: List[uuid.UUID] = []

    for q_id, q_marks in tq_map.items():
        q = _get_or_404(db, Question, q_id, "Question")
        touched_concepts.append(q.concept_id)
        sub = submitted_map.get(q_id)
        sel_opt = sub.selected_option_id if sub else None
        ans_txt = sub.answer_text if sub else None
        t_sec = sub.time_taken_seconds if sub else 0

        is_corr, awarded, _ = _evaluate_single_answer(db, q, q_marks, sel_opt, ans_txt)
        total_score += awarded
        if is_corr is None:
            has_subjective_pending = True
        else:
            evaluated_count += 1
            if is_corr:
                correct_count += 1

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
    attempt.max_score = float(test.total_marks)
    attempt.accuracy_pct = round((correct_count / evaluated_count) * 100.0, 2) if evaluated_count > 0 else 0.0
    attempt.status = "pending_review" if has_subjective_pending else "evaluated"

    db.flush()
    _refresh_concept_performance(db, student.id, touched_concepts, settings)
    db.commit()
    return _build_attempt_review(db, attempt, test.title)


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
    return _build_attempt_review(db, attempt, title)


def _build_attempt_review(db: Session, attempt: TestAttempt, title: str) -> TestAttemptReviewOut:
    rows = db.execute(
        select(StudentAnswer, Question)
        .join(Question, StudentAnswer.question_id == Question.id)
        .where(StudentAnswer.attempt_id == attempt.id)
        .order_by(StudentAnswer.answered_at.asc())
    ).all()

    tq_marks = {}
    if attempt.test_id:
        tq_marks = {
            tq.question_id: float(tq.marks)
            for tq in db.scalars(select(TestQuestion).where(TestQuestion.test_id == attempt.test_id)).all()
        }

    answer_outs: List[AnswerEvaluationOut] = []
    for ans, q in rows:
        max_m = tq_marks.get(q.id, float(q.marks))
        if q.question_type == "mcq":
            corr_opt = db.scalar(
                select(QuestionOption).where(
                    QuestionOption.question_id == q.id, QuestionOption.is_correct.is_(True)
                )
            )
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

    return TestAttemptReviewOut(
        attempt_id=attempt.id,
        test_id=attempt.test_id,
        title=title,
        status=attempt.status,
        started_at=attempt.started_at,
        submitted_at=attempt.submitted_at,
        total_score=float(attempt.total_score),
        max_score=float(attempt.max_score),
        accuracy_pct=float(attempt.accuracy_pct),
        answers=answer_outs,
    )
