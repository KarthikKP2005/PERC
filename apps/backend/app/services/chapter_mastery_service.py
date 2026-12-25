from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import uuid

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.analytics.recommender import RuleBasedQuestionRecommender
from app.models import (
    Chapter,
    Concept,
    ConceptPerformance,
    Question,
    StudentAnswer,
    StudentChapterMastery,
    StudentQuestionExposure,
    StudentSubjectMapping,
    Subject,
    Test,
    TestAttempt,
    TestAttemptQuestion,
    TestQuestion,
)

DEFAULT_PASSING_THRESHOLD_PCT = 80.0


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def is_chapter_mastery_assessment(
    test: Optional[Test], attempt: Optional[TestAttempt] = None
) -> bool:
    if attempt is not None and attempt.attempt_mode == "chapter_mastery":
        return True
    if test is not None and (test.test_type == "chapter_mastery" or bool(test.is_chapter_mastery)):
        return True
    return False


def ensure_student_subject_progression(
    db: Session,
    student_id: uuid.UUID,
    subject_id: uuid.UUID,
) -> List[StudentChapterMastery]:
    """Ensure StudentChapterMastery rows exist; all published chapters are unlocked."""
    chapters = list(
        db.scalars(
            select(Chapter)
            .where(
                Chapter.subject_id == subject_id,
                Chapter.is_published.is_(True),
                Chapter.is_active.is_(True),
            )
            .order_by(Chapter.chapter_number.asc())
        ).all()
    )
    if not chapters:
        return []

    existing_rows = list(
        db.scalars(
            select(StudentChapterMastery).where(
                StudentChapterMastery.student_id == student_id,
                StudentChapterMastery.subject_id == subject_id,
            )
        ).all()
    )
    by_chapter = {row.chapter_id: row for row in existing_rows}

    now = _utcnow()
    ordered_rows: List[StudentChapterMastery] = []

    for ch in chapters:
        scm = by_chapter.get(ch.id)
        if scm is None:
            scm = StudentChapterMastery(
                student_id=student_id,
                subject_id=subject_id,
                chapter_id=ch.id,
                best_mastery_pct=0.0,
                total_attempts=0,
                is_passed=False,
                is_unlocked=True,
                first_unlocked_at=now,
            )
            db.add(scm)
        else:
            if not scm.is_unlocked:
                scm.is_unlocked = True
            if scm.first_unlocked_at is None:
                scm.first_unlocked_at = now
        ordered_rows.append(scm)

    try:
        with db.begin_nested():
            db.flush()
    except IntegrityError:
        existing_rows = list(
            db.scalars(
                select(StudentChapterMastery).where(
                    StudentChapterMastery.student_id == student_id,
                    StudentChapterMastery.subject_id == subject_id,
                )
            ).all()
        )
        by_chapter = {row.chapter_id: row for row in existing_rows}
        ordered_rows = []
        for ch in chapters:
            scm = by_chapter[ch.id]
            if not scm.is_unlocked:
                scm.is_unlocked = True
                if scm.first_unlocked_at is None:
                    scm.first_unlocked_at = now
            ordered_rows.append(scm)
        db.flush()
    return ordered_rows


def ensure_all_student_progressions(db: Session, student_id: uuid.UUID) -> Dict[uuid.UUID, StudentChapterMastery]:
    subj_ids = list(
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
    if not subj_ids:
        return {}

    chapters = list(
        db.scalars(
            select(Chapter)
            .where(
                Chapter.subject_id.in_(subj_ids),
                Chapter.is_published.is_(True),
                Chapter.is_active.is_(True),
            )
            .order_by(Chapter.subject_id.asc(), Chapter.chapter_number.asc())
        ).all()
    )
    if not chapters:
        return {}

    chapters_by_subj: Dict[uuid.UUID, List[Chapter]] = {sid: [] for sid in subj_ids}
    for ch in chapters:
        chapters_by_subj.setdefault(ch.subject_id, []).append(ch)

    existing_rows = list(
        db.scalars(
            select(StudentChapterMastery).where(
                StudentChapterMastery.student_id == student_id,
                StudentChapterMastery.subject_id.in_(subj_ids),
            )
        ).all()
    )
    by_chapter = {row.chapter_id: row for row in existing_rows}

    now = _utcnow()
    new_objs: List[StudentChapterMastery] = []
    dirty = False
    mastery_map: Dict[uuid.UUID, StudentChapterMastery] = {}

    for sid in subj_ids:
        for ch in chapters_by_subj.get(sid, []):
            scm = by_chapter.get(ch.id)
            if scm is None:
                scm = StudentChapterMastery(
                    student_id=student_id,
                    subject_id=sid,
                    chapter_id=ch.id,
                    best_mastery_pct=0.0,
                    total_attempts=0,
                    is_passed=False,
                    is_unlocked=True,
                    first_unlocked_at=now,
                )
                db.add(scm)
                new_objs.append(scm)
                by_chapter[ch.id] = scm
                dirty = True
            else:
                if not scm.is_unlocked:
                    scm.is_unlocked = True
                    dirty = True
                if scm.first_unlocked_at is None:
                    scm.first_unlocked_at = now
                    dirty = True
            mastery_map[ch.id] = scm

    if new_objs or dirty:
        try:
            with db.begin_nested():
                db.flush()
        except IntegrityError:
            existing_rows = list(
                db.scalars(
                    select(StudentChapterMastery).where(
                        StudentChapterMastery.student_id == student_id,
                        StudentChapterMastery.subject_id.in_(subj_ids),
                    )
                ).all()
            )
            by_chapter = {row.chapter_id: row for row in existing_rows}
            mastery_map = {}
            for sid in subj_ids:
                for ch in chapters_by_subj.get(sid, []):
                    scm = by_chapter[ch.id]
                    if not scm.is_unlocked:
                        scm.is_unlocked = True
                        if scm.first_unlocked_at is None:
                            scm.first_unlocked_at = now
                    mastery_map[ch.id] = scm
            db.flush()

    return mastery_map


def require_chapter_unlocked(
    db: Session,
    student_id: uuid.UUID,
    chapter_id: uuid.UUID,
    passing_threshold_pct: float = DEFAULT_PASSING_THRESHOLD_PCT,
) -> StudentChapterMastery:
    """Ensure the published chapter's mastery row exists (sequential lock removed).

    Note: Callers enforce enrollment, active-subject, and published-chapter RBAC.
    """
    _ = passing_threshold_pct
    chapter = db.get(Chapter, chapter_id)
    if chapter is None or not chapter.is_active or not chapter.is_published:
        raise HTTPException(status_code=404, detail="Chapter is not published.")

    rows = ensure_student_subject_progression(db, student_id, chapter.subject_id)
    scm = next((r for r in rows if r.chapter_id == chapter_id), None)
    if scm is None:
        raise HTTPException(status_code=404, detail="Chapter is not published.")
    return scm


def _get_or_create_exposure(
    db: Session,
    student_id: uuid.UUID,
    question_id: uuid.UUID,
    chapter_id: Optional[uuid.UUID],
    concept_id: Optional[uuid.UUID],
) -> StudentQuestionExposure:
    sqe = db.scalar(
        select(StudentQuestionExposure).where(
            StudentQuestionExposure.student_id == student_id,
            StudentQuestionExposure.question_id == question_id,
        )
    )
    if sqe is None:
        sqe = StudentQuestionExposure(
            student_id=student_id,
            question_id=question_id,
            chapter_id=chapter_id,
            concept_id=concept_id,
            exposure_count=0,
            total_correct_attempts=0,
            total_incorrect_attempts=0,
        )
        try:
            with db.begin_nested():
                db.add(sqe)
                db.flush()
        except IntegrityError:
            sqe = db.scalar(
                select(StudentQuestionExposure).where(
                    StudentQuestionExposure.student_id == student_id,
                    StudentQuestionExposure.question_id == question_id,
                )
            )
            if sqe is None:
                raise
    if sqe is not None:
        if sqe.chapter_id is None and chapter_id is not None:
            sqe.chapter_id = chapter_id
        if sqe.concept_id is None and concept_id is not None:
            sqe.concept_id = concept_id
    return sqe


def _bulk_load_or_create_exposures(
    db: Session,
    student_id: uuid.UUID,
    items: List[Tuple[uuid.UUID, Optional[uuid.UUID], Optional[uuid.UUID]]],
) -> Dict[uuid.UUID, StudentQuestionExposure]:
    """
    Batch-load existing StudentQuestionExposure rows and bulk-insert missing ones
    in 1 SELECT + 1 INSERT (with savepoint fallback only on concurrent IntegrityError).
    """
    if not items:
        return {}
    meta_by_qid: Dict[uuid.UUID, Tuple[Optional[uuid.UUID], Optional[uuid.UUID]]] = {}
    for q_id, ch_id, con_id in items:
        prev = meta_by_qid.get(q_id)
        if prev is None:
            meta_by_qid[q_id] = (ch_id, con_id)
        else:
            meta_by_qid[q_id] = (prev[0] or ch_id, prev[1] or con_id)

    q_ids = list(meta_by_qid.keys())
    existing_map: Dict[uuid.UUID, StudentQuestionExposure] = {
        sqe.question_id: sqe
        for sqe in db.scalars(
            select(StudentQuestionExposure).where(
                StudentQuestionExposure.student_id == student_id,
                StudentQuestionExposure.question_id.in_(q_ids),
            )
        ).all()
    }

    missing_objs: List[StudentQuestionExposure] = []
    for q_id, (ch_id, con_id) in meta_by_qid.items():
        sqe = existing_map.get(q_id)
        if sqe is None:
            sqe = StudentQuestionExposure(
                student_id=student_id,
                question_id=q_id,
                chapter_id=ch_id,
                concept_id=con_id,
                exposure_count=0,
                total_correct_attempts=0,
                total_incorrect_attempts=0,
            )
            missing_objs.append(sqe)
            existing_map[q_id] = sqe
        else:
            if sqe.chapter_id is None and ch_id is not None:
                sqe.chapter_id = ch_id
            if sqe.concept_id is None and con_id is not None:
                sqe.concept_id = con_id

    if missing_objs:
        try:
            with db.begin_nested():
                db.add_all(missing_objs)
                db.flush()
        except IntegrityError:
            # Rare concurrent race: re-load all rows safely.
            existing_map = {
                sqe.question_id: sqe
                for sqe in db.scalars(
                    select(StudentQuestionExposure).where(
                        StudentQuestionExposure.student_id == student_id,
                        StudentQuestionExposure.question_id.in_(q_ids),
                    )
                ).all()
            }
            for q_id, (ch_id, con_id) in meta_by_qid.items():
                sqe = existing_map.get(q_id)
                if sqe is None:
                    sqe = _get_or_create_exposure(db, student_id, q_id, ch_id, con_id)
                    existing_map[q_id] = sqe
                else:
                    if sqe.chapter_id is None and ch_id is not None:
                        sqe.chapter_id = ch_id
                    if sqe.concept_id is None and con_id is not None:
                        sqe.concept_id = con_id

    return existing_map


def record_attempt_question_exposures(
    db: Session,
    attempt_id: uuid.UUID,
    student_id: uuid.UUID,
    context: str = "chapter_assessment",
) -> int:
    """
    Idempotently record question exposure once per TestAttemptQuestion snapshot row.
    Resuming or double-starting the same attempt never double-counts exposure.
    """
    db.flush()
    rows = db.execute(
        select(TestAttemptQuestion, Question, Concept.chapter_id)
        .join(Question, TestAttemptQuestion.question_id == Question.id)
        .join(Concept, Question.concept_id == Concept.id)
        .where(
            TestAttemptQuestion.attempt_id == attempt_id,
            TestAttemptQuestion.exposure_recorded.is_(False),
        )
    ).all()
    if not rows:
        return 0

    sqe_map = _bulk_load_or_create_exposures(
        db,
        student_id,
        [(q.id, ch_id, q.concept_id) for _, q, ch_id in rows],
    )
    now = _utcnow()
    recorded = 0
    for taq, q, _ch_id in rows:
        sqe = sqe_map[q.id]
        sqe.exposure_count = int(sqe.exposure_count) + 1
        sqe.last_exposed_at = now
        sqe.last_exposure_context = context
        sqe.last_attempt_id = attempt_id
        taq.exposure_recorded = True
        recorded += 1

    db.flush()
    return recorded


def record_answer_outcomes_exposure(
    db: Session,
    attempt_id: uuid.UUID,
    student_id: uuid.UUID,
    outcomes: List[Tuple[Question, Optional[uuid.UUID], Optional[bool]]],
    context: str = "practice",
    increment_exposure: bool = False,
) -> None:
    """
    Update exposure answer correctness outcomes without duplicating exposure_count
    for the same attempt event.
    """
    if not outcomes:
        return
    sqe_map = _bulk_load_or_create_exposures(
        db,
        student_id,
        [(q.id, ch_id, q.concept_id) for q, ch_id, _ in outcomes],
    )
    now = _utcnow()
    for q, _ch_id, is_corr in outcomes:
        sqe = sqe_map[q.id]
        if increment_exposure and sqe.last_attempt_id != attempt_id:
            sqe.exposure_count = int(sqe.exposure_count) + 1
            sqe.last_exposed_at = now
        sqe.last_answered_at = now
        sqe.last_exposure_context = context
        sqe.last_attempt_id = attempt_id
        if is_corr is True:
            sqe.last_is_correct = True
            sqe.total_correct_attempts = int(sqe.total_correct_attempts) + 1
        elif is_corr is False:
            sqe.last_is_correct = False
            sqe.total_incorrect_attempts = int(sqe.total_incorrect_attempts) + 1
    db.flush()


def compute_80_20_allocation(total_target: int, has_prior_chapters: bool) -> Tuple[int, int]:
    if total_target <= 0:
        return (0, 0)
    if not has_prior_chapters:
        return (total_target, 0)
    rev_target = round(total_target * 0.20)
    cur_target = max(1, total_target - rev_target)
    return (cur_target, rev_target)


def select_cumulative_revision_candidates(
    db: Session,
    student_id: uuid.UUID,
    subject_id: uuid.UUID,
    current_chapter_number: int,
    limit: int,
    excluded_ids: Optional[set] = None,
    prev_attempt_question_ids: Optional[set] = None,
    practice_only: bool = False,
) -> List[Dict[str, Any]]:
    """
    Select eligible adaptive revision questions from previously passed chapters
    of the same active enrolled subject, ranking by weak concepts, mistakes,
    chapter recency, and low question exposure.
    """
    if limit <= 0:
        return []

    excluded = excluded_ids or set()
    enrolled = db.scalar(
        select(StudentSubjectMapping.id).where(
            StudentSubjectMapping.student_id == student_id,
            StudentSubjectMapping.subject_id == subject_id,
            StudentSubjectMapping.is_active.is_(True),
        )
    )
    if enrolled is None:
        return []

    q_stmt = (
        select(Question, Concept, Chapter, Subject, StudentChapterMastery)
        .join(Concept, Question.concept_id == Concept.id)
        .join(Chapter, Concept.chapter_id == Chapter.id)
        .join(Subject, Chapter.subject_id == Subject.id)
        .join(
            StudentChapterMastery,
            (StudentChapterMastery.chapter_id == Chapter.id)
            & (StudentChapterMastery.student_id == student_id),
        )
        .where(
            Subject.id == subject_id,
            Subject.is_active.is_(True),
            Chapter.is_published.is_(True),
            Chapter.is_active.is_(True),
            Chapter.chapter_number < current_chapter_number,
            StudentChapterMastery.is_unlocked.is_(True),
            StudentChapterMastery.is_passed.is_(True),
            Concept.is_active.is_(True),
            Concept.syllabus_status != "archived",
            Question.is_active.is_(True),
        )
    )
    if practice_only:
        q_stmt = q_stmt.where(Question.question_type.in_(["mcq", "numerical"]))

    rows = db.execute(q_stmt).all()
    if not rows:
        return []

    cand_q_ids = [q.id for q, _, _, _, _ in rows if q.id not in excluded]
    if not cand_q_ids:
        return []

    concept_ids = list({c.id for _, c, _, _, _ in rows})
    chap_ids = list({ch.id for _, _, ch, _, _ in rows})

    exp_map = {
        e.question_id: e
        for e in db.scalars(
            select(StudentQuestionExposure).where(
                StudentQuestionExposure.student_id == student_id,
                StudentQuestionExposure.question_id.in_(cand_q_ids),
            )
        ).all()
    }
    cp_map = {
        cp.concept_id: cp
        for cp in db.scalars(
            select(ConceptPerformance).where(
                ConceptPerformance.student_id == student_id,
                ConceptPerformance.concept_id.in_(concept_ids),
            )
        ).all()
    }

    # Latest answered timestamp per chapter across StudentAnswer (practice + tests)
    chap_last_ans = dict(
        db.execute(
            select(Concept.chapter_id, StudentAnswer.answered_at)
            .join(Question, StudentAnswer.question_id == Question.id)
            .join(Concept, Question.concept_id == Concept.id)
            .where(
                StudentAnswer.student_id == student_id,
                Concept.chapter_id.in_(chap_ids),
            )
            .order_by(StudentAnswer.answered_at.asc())
        ).all()
    )

    # Recent concept accuracy from latest 5 evaluated StudentAnswers per concept
    recent_ans_rows = db.execute(
        select(Question.concept_id, StudentAnswer.is_correct)
        .join(StudentAnswer, StudentAnswer.question_id == Question.id)
        .where(
            StudentAnswer.student_id == student_id,
            Question.concept_id.in_(concept_ids),
            StudentAnswer.is_correct.is_not(None),
        )
        .order_by(StudentAnswer.answered_at.desc())
    ).all()
    recent_by_concept: Dict[uuid.UUID, List[bool]] = {}
    for cid, is_corr in recent_ans_rows:
        bucket = recent_by_concept.setdefault(cid, [])
        if len(bucket) < 5 and is_corr is not None:
            bucket.append(bool(is_corr))

    candidates: List[Dict[str, Any]] = []
    for q, con, ch, subj, scm in rows:
        if q.id in excluded:
            continue
        exp = exp_map.get(q.id)
        cp = cp_map.get(con.id)
        rec_list = recent_by_concept.get(con.id, [])
        rec_acc = (sum(1 for r in rec_list if r) / len(rec_list)) * 100.0 if rec_list else (
            float(cp.accuracy_pct) if cp is not None else None
        )
        last_practiced = chap_last_ans.get(ch.id) or scm.last_attempted_at or scm.passed_at

        candidates.append(
            {
                "id": q.id,
                "question": q,
                "concept_id": con.id,
                "concept_title": con.title,
                "chapter_id": ch.id,
                "chapter_number": ch.chapter_number,
                "chapter_title": ch.title,
                "subject_id": subj.id,
                "subject_name": subj.name,
                "chapter_distance": max(1, current_chapter_number - ch.chapter_number),
                "chapter_last_practiced_at": last_practiced,
                "concept_mastery_status": cp.mastery_status if cp else "insufficient_data",
                "concept_recent_accuracy_pct": rec_acc,
                "concept_attempted_count": int(cp.attempted_count) if cp else 0,
                "concept_incorrect_count": int(cp.incorrect_count) if cp else 0,
                "exposure_count": int(exp.exposure_count) if exp else 0,
                "last_exposed_at": exp.last_exposed_at if exp else None,
                "last_is_correct": exp.last_is_correct if exp else None,
                "total_incorrect_attempts": int(exp.total_incorrect_attempts) if exp else 0,
            }
        )

    recommender = RuleBasedQuestionRecommender()
    return recommender.rank_cumulative_revision_candidates(
        candidates,
        limit=limit,
        now=_utcnow(),
        prev_attempt_question_ids=prev_attempt_question_ids,
    )


def select_chapter_assessment_questions(
    db: Session,
    student_id: uuid.UUID,
    chapter_id: uuid.UUID,
    desired_count: int = 10,
    base_test_id: Optional[uuid.UUID] = None,
) -> List[Tuple[Question, float, str]]:
    """
    Select questions for a chapter mastery assessment:
    - Chapter 1: 100% current-chapter questions.
    - Chapter 2+: Targets ~80% current-chapter and ~20% adaptive cumulative revision
      questions from previously completed chapters of the same active enrolled subject,
      falling back cleanly to current-chapter questions if the revision pool is small.
    - Teacher-authored chapter mastery tests preserve their current-chapter questions on
      attempt 1 and integrate adaptive revision safely on Chapter 2+.
    """
    chapter = db.get(Chapter, chapter_id)
    if chapter is None:
        raise HTTPException(status_code=404, detail="Chapter not found.")

    ensure_student_subject_progression(db, student_id, chapter.subject_id)

    ordered_ch_ids = list(
        db.scalars(
            select(Chapter.id)
            .where(
                Chapter.subject_id == chapter.subject_id,
                Chapter.is_published.is_(True),
                Chapter.is_active.is_(True),
            )
            .order_by(Chapter.chapter_number.asc())
        ).all()
    )
    has_prior_chapters = chapter.id in ordered_ch_ids and ordered_ch_ids.index(chapter.id) > 0

    prior_attempts = list(
        db.scalars(
            select(TestAttempt)
            .outerjoin(Test, TestAttempt.test_id == Test.id)
            .where(
                TestAttempt.student_id == student_id,
                TestAttempt.status != "in_progress",
                or_(
                    TestAttempt.chapter_id == chapter_id,
                    Test.chapter_id == chapter_id,
                ),
                or_(
                    TestAttempt.attempt_mode == "chapter_mastery",
                    Test.test_type == "chapter_mastery",
                    Test.is_chapter_mastery.is_(True),
                ),
            )
            .order_by(TestAttempt.submitted_at.desc(), TestAttempt.created_at.desc())
        ).all()
    )

    last_attempt_q_ids = set()
    if prior_attempts:
        last_attempt_q_ids.update(
            db.scalars(
                select(TestAttemptQuestion.question_id).where(
                    TestAttemptQuestion.attempt_id == prior_attempts[0].id
                )
            ).all()
        )

    teacher_tq_rows: List[Tuple[TestQuestion, Question]] = []
    if base_test_id is not None:
        teacher_tq_rows = list(
            db.execute(
                select(TestQuestion, Question)
                .join(Question, TestQuestion.question_id == Question.id)
                .where(
                    TestQuestion.test_id == base_test_id,
                    Question.is_active.is_(True),
                )
                .order_by(TestQuestion.order_index.asc())
            ).all()
        )
        prior_for_this_test = [a for a in prior_attempts if a.test_id == base_test_id]
        if not prior_for_this_test and teacher_tq_rows:
            specs: List[Tuple[Question, float, str]] = [
                (q, float(tq.marks), tq.question_role or "current_chapter")
                for tq, q in teacher_tq_rows
            ]
            has_explicit_revision = any(role == "revision" for _, _, role in specs)
            if has_prior_chapters and not has_explicit_revision:
                rev_target = max(1, round(len(teacher_tq_rows) * 0.25)) if len(teacher_tq_rows) >= 2 else 0
                if rev_target > 0:
                    existing_ids = {q.id for q, _, _ in specs}
                    rev_picks = select_cumulative_revision_candidates(
                        db,
                        student_id,
                        chapter.subject_id,
                        chapter.chapter_number,
                        limit=rev_target,
                        excluded_ids=existing_ids,
                        prev_attempt_question_ids=last_attempt_q_ids,
                    )
                    for item in rev_picks:
                        rq: Question = item["question"]
                        specs.append((rq, float(rq.marks), "revision"))
            return specs

    active_questions = list(
        db.scalars(
            select(Question)
            .join(Concept, Question.concept_id == Concept.id)
            .where(
                Concept.chapter_id == chapter_id,
                Concept.is_active.is_(True),
                Concept.syllabus_status != "archived",
                Question.is_active.is_(True),
            )
            .order_by(Concept.order_index.asc(), Question.created_at.asc(), Question.id.asc())
        ).all()
    )
    if not active_questions:
        if teacher_tq_rows:
            return [
                (q, float(tq.marks), tq.question_role or "current_chapter")
                for tq, q in teacher_tq_rows
            ]
        raise HTTPException(
            status_code=400,
            detail="No active assessment questions are available for this chapter yet.",
        )

    total_target = len(teacher_tq_rows) if teacher_tq_rows else desired_count
    cur_target, rev_target = compute_80_20_allocation(total_target, has_prior_chapters=has_prior_chapters)

    rev_selected: List[Tuple[Question, float, str]] = []
    if rev_target > 0:
        rev_picks = select_cumulative_revision_candidates(
            db,
            student_id,
            chapter.subject_id,
            chapter.chapter_number,
            limit=rev_target,
            prev_attempt_question_ids=last_attempt_q_ids,
        )
        for item in rev_picks:
            rq = item["question"]
            rev_selected.append((rq, float(rq.marks), "revision"))

    # If eligible revision pool was insufficient, allocate remaining slots to current chapter
    needed_current = max(1, total_target - len(rev_selected))
    needed_current = min(needed_current, len(active_questions))

    prior_ids = [a.id for a in prior_attempts]
    seen_q_ids = set()
    if prior_ids:
        seen_q_ids.update(
            db.scalars(
                select(TestAttemptQuestion.question_id).where(
                    TestAttemptQuestion.attempt_id.in_(prior_ids)
                )
            ).all()
        )
        seen_q_ids.update(
            db.scalars(
                select(StudentAnswer.question_id).where(
                    StudentAnswer.attempt_id.in_(prior_ids)
                )
            ).all()
        )

    q_ids_in_bank = [q.id for q in active_questions]
    exp_counts = {
        e.question_id: int(e.exposure_count)
        for e in db.scalars(
            select(StudentQuestionExposure).where(
                StudentQuestionExposure.student_id == student_id,
                StudentQuestionExposure.question_id.in_(q_ids_in_bank),
            )
        ).all()
    }
    incorrect_q_ids = set(
        db.scalars(
            select(StudentAnswer.question_id).where(
                StudentAnswer.student_id == student_id,
                StudentAnswer.question_id.in_(q_ids_in_bank),
                StudentAnswer.is_correct.is_(False),
            )
        ).all()
    )

    concept_ids = list({q.concept_id for q in active_questions})
    weak_concept_ids = set(
        db.scalars(
            select(ConceptPerformance.concept_id).where(
                ConceptPerformance.student_id == student_id,
                ConceptPerformance.concept_id.in_(concept_ids),
                ConceptPerformance.mastery_status.in_(["requires_attention", "needs_improvement"]),
            )
        ).all()
    )

    def _base_rank(q: Question) -> Tuple[int, int, int, int, str]:
        unseen_tier = 0 if q.id not in seen_q_ids else 1
        exp_tier = exp_counts.get(q.id, 0)
        incorrect_tier = 0 if q.id in incorrect_q_ids else 1
        weak_tier = 0 if q.concept_id in weak_concept_ids else 1
        return (unseen_tier, exp_tier, incorrect_tier, weak_tier, str(q.id))

    buckets: Dict[str, List[Question]] = {"easy": [], "medium": [], "hard": []}
    for q in sorted(active_questions, key=_base_rank):
        buckets.setdefault(q.difficulty, []).append(q)

    selected_cur: List[Question] = []
    rev_id_set = {q.id for q, _, _ in rev_selected}
    for pass_unseen_only in (True, False):
        if len(selected_cur) >= needed_current:
            break
        added = True
        while added and len(selected_cur) < needed_current:
            added = False
            for diff in ("easy", "medium", "hard"):
                if len(selected_cur) >= needed_current:
                    break
                used_set = rev_id_set | {s.id for s in selected_cur}
                candidate = next(
                    (
                        q
                        for q in buckets[diff]
                        if q.id not in used_set
                        and (not pass_unseen_only or q.id not in seen_q_ids)
                    ),
                    None,
                )
                if candidate is not None:
                    selected_cur.append(candidate)
                    added = True

    marks_override = {tq.question_id: float(tq.marks) for tq, _ in teacher_tq_rows}
    cur_specs: List[Tuple[Question, float, str]] = [
        (q, marks_override.get(q.id, float(q.marks)), "current_chapter")
        for q in selected_cur
    ]
    return cur_specs + rev_selected


def recalculate_chapter_mastery_from_attempt(
    db: Session,
    attempt: TestAttempt,
    test: Optional[Test] = None,
    default_threshold_pct: float = DEFAULT_PASSING_THRESHOLD_PCT,
) -> Optional[Dict[str, Any]]:
    """
    Compute marks-based chapter mastery percentage exclusively from current-chapter questions.
    If subjective questions remain pending review, defer pass/fail & unlock until evaluation completes.
    """
    if test is None and attempt.test_id is not None:
        test = db.get(Test, attempt.test_id)

    if not is_chapter_mastery_assessment(test, attempt):
        return None

    chapter_id = attempt.chapter_id or (test.chapter_id if test else None)
    if chapter_id is None:
        return None

    chapter = db.get(Chapter, chapter_id)
    if chapter is None:
        return None

    threshold = (
        float(test.passing_threshold_pct)
        if test is not None and test.passing_threshold_pct is not None
        else float(default_threshold_pct)
    )

    # Load question specs from per-attempt snapshot, falling back to TestQuestion
    snap_rows = list(
        db.scalars(
            select(TestAttemptQuestion)
            .where(TestAttemptQuestion.attempt_id == attempt.id)
            .order_by(TestAttemptQuestion.order_index.asc())
        ).all()
    )
    if snap_rows:
        specs = [(r.question_id, float(r.marks), r.question_role) for r in snap_rows]
    elif test is not None:
        tq_rows = list(
            db.scalars(
                select(TestQuestion)
                .where(TestQuestion.test_id == test.id)
                .order_by(TestQuestion.order_index.asc())
            ).all()
        )
        specs = [(r.question_id, float(r.marks), r.question_role) for r in tq_rows]
    else:
        return None

    q_ids = [qid for qid, _, _ in specs]
    q_chap_map = dict(
        db.execute(
            select(Question.id, Concept.chapter_id)
            .join(Concept, Question.concept_id == Concept.id)
            .where(Question.id.in_(q_ids))
        ).all()
    )
    ans_map = {
        a.question_id: a
        for a in db.scalars(select(StudentAnswer).where(StudentAnswer.attempt_id == attempt.id)).all()
    }

    current_earned = 0.0
    current_max = 0.0
    revision_earned = 0.0
    revision_max = 0.0
    pending_current_subjective = False

    for qid, q_marks, q_role in specs:
        ans = ans_map.get(qid)
        if q_role == "revision":
            revision_max += q_marks
            if ans is not None and ans.is_correct is not None:
                revision_earned += float(ans.marks_awarded)
            continue

        # Only current_chapter questions actually belonging to the assessed chapter count
        if q_chap_map.get(qid) != chapter_id:
            continue

        current_max += q_marks
        if ans is None or ans.is_correct is None:
            pending_current_subjective = True
        else:
            current_earned += float(ans.marks_awarded)

    attempt.revision_score = round(revision_earned, 2)
    attempt.revision_max_score = round(revision_max, 2)

    ensure_student_subject_progression(db, attempt.student_id, chapter.subject_id)
    scm = db.scalar(
        select(StudentChapterMastery).where(
            StudentChapterMastery.student_id == attempt.student_id,
            StudentChapterMastery.chapter_id == chapter_id,
        )
    )

    if attempt.status == "pending_review" or pending_current_subjective:
        attempt.chapter_mastery_pct = None
        attempt.chapter_passed = None
        if scm is not None:
            scm.last_attempted_at = attempt.submitted_at or _utcnow()
            scm.latest_attempt_id = attempt.id
        db.flush()
        return {
            "is_chapter_mastery": True,
            "passing_threshold_pct": threshold,
            "chapter_mastery_pct": None,
            "chapter_passed": None,
            "next_chapter_unlocked": False,
            "next_chapter_id": None,
            "next_chapter_title": None,
        }

    mastery_pct = round((current_earned / current_max) * 100.0, 2) if current_max > 0 else 0.0
    passed = mastery_pct >= threshold
    attempt.chapter_mastery_pct = mastery_pct
    attempt.chapter_passed = passed
    db.flush()

    # Re-aggregate all evaluated attempts for this student & chapter to keep best/pass monotonic
    evaluated_attempts = list(
        db.scalars(
            select(TestAttempt)
            .outerjoin(Test, TestAttempt.test_id == Test.id)
            .where(
                TestAttempt.student_id == attempt.student_id,
                TestAttempt.status == "evaluated",
                or_(
                    TestAttempt.chapter_id == chapter_id,
                    Test.chapter_id == chapter_id,
                ),
                or_(
                    TestAttempt.attempt_mode == "chapter_mastery",
                    Test.test_type == "chapter_mastery",
                    Test.is_chapter_mastery.is_(True),
                ),
            )
            .order_by(TestAttempt.submitted_at.asc(), TestAttempt.created_at.asc())
        ).all()
    )

    now = _utcnow()
    next_chapter_unlocked = False
    next_chapter_id: Optional[uuid.UUID] = None
    next_chapter_title: Optional[str] = None

    if scm is not None:
        scores = [
            float(a.chapter_mastery_pct)
            for a in evaluated_attempts
            if a.chapter_mastery_pct is not None
        ]
        scm.total_attempts = len(evaluated_attempts)
        scm.best_mastery_pct = max(scores) if scores else mastery_pct
        scm.latest_mastery_pct = mastery_pct
        scm.latest_attempt_id = attempt.id
        scm.last_attempted_at = attempt.submitted_at or now
        if any(bool(a.chapter_passed) for a in evaluated_attempts):
            scm.is_passed = True
            if scm.passed_at is None:
                scm.passed_at = attempt.submitted_at or now
            if scm.passed_attempt_id is None and passed:
                scm.passed_attempt_id = attempt.id

        db.flush()
        # Re-evaluate sequential unlock in the same subject
        next_ch = db.scalar(
            select(Chapter)
            .where(
                Chapter.subject_id == chapter.subject_id,
                Chapter.is_published.is_(True),
                Chapter.is_active.is_(True),
                Chapter.chapter_number > chapter.chapter_number,
            )
            .order_by(Chapter.chapter_number.asc())
            .limit(1)
        )
        was_next_unlocked = False
        if next_ch is not None:
            next_scm_before = db.scalar(
                select(StudentChapterMastery).where(
                    StudentChapterMastery.student_id == attempt.student_id,
                    StudentChapterMastery.chapter_id == next_ch.id,
                )
            )
            was_next_unlocked = bool(next_scm_before and next_scm_before.is_unlocked)

        ensure_student_subject_progression(db, attempt.student_id, chapter.subject_id)

        if next_ch is not None and scm.is_passed:
            next_chapter_id = next_ch.id
            next_chapter_title = next_ch.title
            next_scm_after = db.scalar(
                select(StudentChapterMastery).where(
                    StudentChapterMastery.student_id == attempt.student_id,
                    StudentChapterMastery.chapter_id == next_ch.id,
                )
            )
            if next_scm_after and next_scm_after.is_unlocked:
                next_chapter_unlocked = True if (passed or not was_next_unlocked) else False

    return {
        "is_chapter_mastery": True,
        "passing_threshold_pct": threshold,
        "chapter_mastery_pct": mastery_pct,
        "chapter_passed": passed,
        "next_chapter_unlocked": next_chapter_unlocked,
        "next_chapter_id": next_chapter_id,
        "next_chapter_title": next_chapter_title,
    }
