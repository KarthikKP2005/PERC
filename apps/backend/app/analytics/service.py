from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, Iterable, List, Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.analytics.engine import ConceptMetrics, RuleBasedMasteryCalculator
from app.analytics.recommender import RuleBasedQuestionRecommender
from app.automation.notifications import NotificationDispatcher
from app.core.config import Settings
from app.models import (
    Chapter,
    Concept,
    ConceptPerformance,
    ConceptTeachingProgress,
    Question,
    RevisionSchedule,
    SchoolClass,
    StudentAnswer,
    StudentChapterMastery,
    StudentProfile,
    StudentQuestionExposure,
    StudentSubjectMapping,
    Subject,
    TeacherProfile,
    TeacherStudentMapping,
    Test,
    TestAttempt,
    User,
)
from app.schemas.analytics import (
    AdminAnalyticsOverviewOut,
    AdminConceptAnalyticsOut,
    AdminStudentAttentionOut,
    AdminSubjectAnalyticsOut,
    AttemptTrendPointOut,
    ChapterProgressOut,
    ConceptMasteryBreakdownOut,
    CumulativeRevisionQuestionOut,
    IncorrectQuestionOut,
    RecommendedQuestionOut,
    RevisionScheduleItemOut,
    StudentProgressOut,
    SubjectPerformanceOut,
    TeacherStudentAnalyticsOut,
    TestHistoryItemOut,
    WeakConceptDetailOut,
    WeakConceptsResponseOut,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _fetch_concept_attempt_records(
    db: Session, student_id: uuid.UUID, concept_id: uuid.UUID
) -> List[Dict[str, Any]]:
    rows = db.execute(
        select(
            StudentAnswer.question_id,
            StudentAnswer.is_correct,
            StudentAnswer.time_taken_seconds,
            StudentAnswer.answered_at,
            Question.difficulty,
            Question.question_type,
        )
        .join(Question, StudentAnswer.question_id == Question.id)
        .where(
            StudentAnswer.student_id == student_id,
            Question.concept_id == concept_id,
            StudentAnswer.is_correct.is_not(None),
        )
        .order_by(StudentAnswer.answered_at.asc())
    ).all()
    return [
        {
            "question_id": q_id,
            "is_correct": is_corr,
            "time_taken_seconds": t_sec or 0,
            "answered_at": ans_at,
            "difficulty": diff,
            "question_type": q_type,
        }
        for q_id, is_corr, t_sec, ans_at, diff, q_type in rows
    ]


def recalculate_student_concept_performance(
    db: Session,
    student_id: uuid.UUID,
    concept_ids: Iterable[uuid.UUID],
    settings: Settings,
) -> Dict[uuid.UUID, ConceptMetrics]:
    """Recompute multi-factor ConceptPerformance & synchronize RevisionSchedule."""
    calculator = RuleBasedMasteryCalculator(settings)
    recommender = RuleBasedQuestionRecommender()
    now = _utcnow()
    today = date.today()
    computed: Dict[uuid.UUID, ConceptMetrics] = {}

    for concept_id in set(concept_ids):
        records = _fetch_concept_attempt_records(db, student_id, concept_id)
        metrics = calculator.compute(records)
        computed[concept_id] = metrics
        if metrics.attempted_count == 0:
            continue

        perf = db.scalar(
            select(ConceptPerformance).where(
                ConceptPerformance.student_id == student_id,
                ConceptPerformance.concept_id == concept_id,
            )
        )
        if perf is None:
            perf = ConceptPerformance(
                student_id=student_id,
                concept_id=concept_id,
                attempted_count=metrics.attempted_count,
                correct_count=metrics.correct_count,
                incorrect_count=metrics.incorrect_count,
                accuracy_pct=metrics.raw_accuracy_pct,
                avg_time_seconds=metrics.avg_time_seconds,
                mastery_status=metrics.mastery_status,
                last_attempted_at=now,
            )
            db.add(perf)
        else:
            perf.attempted_count = metrics.attempted_count
            perf.correct_count = metrics.correct_count
            perf.incorrect_count = metrics.incorrect_count
            perf.accuracy_pct = metrics.raw_accuracy_pct
            perf.avg_time_seconds = metrics.avg_time_seconds
            perf.mastery_status = metrics.mastery_status
            perf.last_attempted_at = now

        # Manage revision schedule cleanly
        pending_rev = db.scalar(
            select(RevisionSchedule).where(
                RevisionSchedule.student_id == student_id,
                RevisionSchedule.concept_id == concept_id,
                RevisionSchedule.status == "pending",
            )
        )
        if metrics.mastery_status in ("requires_attention", "needs_improvement"):
            candidates = [
                {
                    "id": q.id,
                    "difficulty": q.difficulty,
                    "question_type": q.question_type,
                }
                for q in db.scalars(
                    select(Question).where(
                        Question.concept_id == concept_id,
                        Question.is_active.is_(True),
                        Question.question_type.in_(["mcq", "numerical"]),
                    )
                ).all()
            ]
            rec_ids = [
                str(qid)
                for qid in recommender.select_questions(
                    candidates, records, metrics.mastery_status, limit=4
                )
            ]
            target_date = (
                today + timedelta(days=1)
                if metrics.mastery_status == "requires_attention"
                else today + timedelta(days=3)
            )
            priority = "high" if metrics.mastery_status == "requires_attention" else "medium"
            if pending_rev is None:
                db.add(
                    RevisionSchedule(
                        student_id=student_id,
                        concept_id=concept_id,
                        source_type="weak_concept",
                        scheduled_for=target_date,
                        priority=priority,
                        status="pending",
                        recommended_question_ids=rec_ids,
                    )
                )
                stu = db.get(StudentProfile, student_id)
                con = db.get(Concept, concept_id)
                if stu is not None and con is not None:
                    NotificationDispatcher(settings).send_fcm_reminder(
                        db,
                        stu.user_id,
                        "revision_reminder",
                        f"Revision Reminder: {con.title}",
                        f"Scheduled {priority}-priority practice revision for {con.title} on {target_date}.",
                        {"concept_id": str(concept_id), "scheduled_for": str(target_date)},
                    )
            else:
                pending_rev.priority = priority
                pending_rev.scheduled_for = target_date
                pending_rev.recommended_question_ids = rec_ids
        elif metrics.mastery_status == "strong" and pending_rev is not None:
            pending_rev.status = "completed"

    return computed


def _fetch_concept_attempt_records_batch(
    db: Session, student_id: uuid.UUID, concept_ids: Iterable[uuid.UUID]
) -> Dict[uuid.UUID, List[Dict[str, Any]]]:
    ids = list(set(concept_ids))
    if not ids:
        return {}
    rows = db.execute(
        select(
            Question.concept_id,
            StudentAnswer.question_id,
            StudentAnswer.is_correct,
            StudentAnswer.time_taken_seconds,
            StudentAnswer.answered_at,
            Question.difficulty,
            Question.question_type,
        )
        .join(Question, StudentAnswer.question_id == Question.id)
        .where(
            StudentAnswer.student_id == student_id,
            Question.concept_id.in_(ids),
            StudentAnswer.is_correct.is_not(None),
        )
        .order_by(StudentAnswer.answered_at.asc())
    ).all()
    grouped: Dict[uuid.UUID, List[Dict[str, Any]]] = {cid: [] for cid in ids}
    for c_id, q_id, is_corr, t_sec, ans_at, diff, q_type in rows:
        grouped[c_id].append(
            {
                "question_id": q_id,
                "is_correct": is_corr,
                "time_taken_seconds": t_sec or 0,
                "answered_at": ans_at,
                "difficulty": diff,
                "question_type": q_type,
            }
        )
    return grouped


def _build_concept_breakdown(
    concept: Concept,
    chapter: Chapter,
    subject: Subject,
    records: List[Dict[str, Any]],
    calculator: RuleBasedMasteryCalculator,
) -> ConceptMasteryBreakdownOut:
    metrics = calculator.compute(records)
    return ConceptMasteryBreakdownOut(
        concept_id=concept.id,
        concept_title=concept.title,
        chapter_id=chapter.id,
        chapter_title=chapter.title,
        subject_id=subject.id,
        subject_name=subject.name,
        syllabus_status=concept.syllabus_status,
        attempted_count=metrics.attempted_count,
        correct_count=metrics.correct_count,
        incorrect_count=metrics.incorrect_count,
        raw_accuracy_pct=metrics.raw_accuracy_pct,
        difficulty_weighted_pct=metrics.difficulty_weighted_pct,
        recent_accuracy_pct=metrics.recent_accuracy_pct,
        consistency_pct=metrics.consistency_pct,
        mastery_score=metrics.mastery_score,
        avg_time_seconds=metrics.avg_time_seconds,
        mastery_status=metrics.mastery_status,
        is_sufficient_data=metrics.is_sufficient_data,
    )


def get_student_progress(
    db: Session, student_id: uuid.UUID, settings: Settings
) -> StudentProgressOut:
    student = db.get(StudentProfile, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found.")
    user = db.get(User, student.user_id)
    calculator = RuleBasedMasteryCalculator(settings)

    subject_ids = list(
        db.scalars(
            select(StudentSubjectMapping.subject_id).where(
                StudentSubjectMapping.student_id == student.id,
                StudentSubjectMapping.is_active.is_(True),
            )
        ).all()
    )
    all_mapped_subjects = (
        list(
            db.scalars(
                select(Subject)
                .where(Subject.id.in_(subject_ids))
                .order_by(Subject.name.asc())
            ).all()
        )
        if subject_ids
        else []
    )
    attempted_subj_ids = set(
        db.scalars(
            select(Chapter.subject_id)
            .join(Concept, Concept.chapter_id == Chapter.id)
            .join(Question, Question.concept_id == Concept.id)
            .join(StudentAnswer, StudentAnswer.question_id == Question.id)
            .where(StudentAnswer.student_id == student.id)
            .distinct()
        ).all()
    )
    # Show active enrolled subjects, plus archived subjects if historical attempts exist
    subjects = [s for s in all_mapped_subjects if s.is_active or s.id in attempted_subj_ids]
    target_subject_ids = [s.id for s in subjects]

    concept_breakdowns: List[ConceptMasteryBreakdownOut] = []
    subject_perf_out: List[SubjectPerformanceOut] = []
    chapter_prog_out: List[ChapterProgressOut] = []

    if target_subject_ids:
        from app.services.chapter_mastery_service import ensure_all_student_progressions

        mastery_by_ch = ensure_all_student_progressions(db, student.id)
        archived_subj_ids = [s.id for s in subjects if not s.is_active]
        if archived_subj_ids:
            for m in db.scalars(
                select(StudentChapterMastery).where(
                    StudentChapterMastery.student_id == student.id,
                    StudentChapterMastery.subject_id.in_(archived_subj_ids),
                )
            ).all():
                mastery_by_ch[m.chapter_id] = m

        all_chapters = list(
            db.scalars(
                select(Chapter)
                .where(
                    Chapter.subject_id.in_(target_subject_ids),
                    Chapter.is_published.is_(True),
                    Chapter.is_active.is_(True),
                )
                .order_by(Chapter.subject_id.asc(), Chapter.chapter_number.asc())
            ).all()
        )
        chapters_by_subj: Dict[uuid.UUID, List[Chapter]] = {sid: [] for sid in target_subject_ids}
        for ch in all_chapters:
            chapters_by_subj[ch.subject_id].append(ch)

        all_chapter_ids = [ch.id for ch in all_chapters]
        all_concepts = (
            list(
                db.scalars(
                    select(Concept)
                    .where(
                        Concept.chapter_id.in_(all_chapter_ids),
                        Concept.is_active.is_(True),
                        Concept.syllabus_status != "archived",
                    )
                    .order_by(Concept.chapter_id.asc(), Concept.order_index.asc())
                ).all()
            )
            if all_chapter_ids
            else []
        )
        concepts_by_ch: Dict[uuid.UUID, List[Concept]] = {cid: [] for cid in all_chapter_ids}
        for c in all_concepts:
            concepts_by_ch[c.chapter_id].append(c)

        all_class_ids = list({s.class_id for s in subjects if s.class_id is not None})
        taught_by_class: Dict[uuid.UUID, set] = {cid: set() for cid in all_class_ids}
        if all_class_ids:
            for cls_id, con_id in db.execute(
                select(ConceptTeachingProgress.class_id, ConceptTeachingProgress.concept_id).where(
                    ConceptTeachingProgress.class_id.in_(all_class_ids),
                    ConceptTeachingProgress.is_completed.is_(True),
                )
            ).all():
                taught_by_class.setdefault(cls_id, set()).add(con_id)

        records_by_concept = _fetch_concept_attempt_records_batch(
            db, student.id, [c.id for c in all_concepts]
        )

        for subj in subjects:
            subj_attempted = 0
            subj_correct = 0
            subj_mastered = 0
            subj_core_total = 0
            taught_set = taught_by_class.get(subj.class_id, set())

            for ch in chapters_by_subj.get(subj.id, []):
                concepts = concepts_by_ch.get(ch.id, [])
                ch_core_concepts = [c for c in concepts if c.syllabus_status == "active"]
                ch_mastered = 0
                ch_taught = 0

                for c in concepts:
                    breakdown = _build_concept_breakdown(
                        c, ch, subj, records_by_concept.get(c.id, []), calculator
                    )
                    concept_breakdowns.append(breakdown)
                    subj_attempted += breakdown.attempted_count
                    subj_correct += breakdown.correct_count
                    if c.syllabus_status == "active":
                        if breakdown.mastery_status == "strong":
                            ch_mastered += 1
                        if c.id in taught_set:
                            ch_taught += 1

                total_core = len(ch_core_concepts)
                subj_core_total += total_core
                subj_mastered += ch_mastered
                scm = mastery_by_ch.get(ch.id)
                chapter_prog_out.append(
                    ChapterProgressOut(
                        chapter_id=ch.id,
                        chapter_title=ch.title,
                        subject_name=subj.name,
                        total_core_concepts=total_core,
                        mastered_concepts=ch_mastered,
                        student_mastery_pct=round((ch_mastered / total_core) * 100.0, 2) if total_core else 0.0,
                        teaching_completed_concepts=ch_taught,
                        teaching_completion_pct=round((ch_taught / total_core) * 100.0, 2) if total_core else 0.0,
                        is_unlocked=bool(scm.is_unlocked) if scm is not None else True,
                        is_passed=bool(scm.is_passed) if scm is not None else False,
                        chapter_mastery_pct=float(scm.best_mastery_pct) if scm is not None else 0.0,
                    )
                )

            subject_perf_out.append(
                SubjectPerformanceOut(
                    subject_id=subj.id,
                    subject_name=subj.name,
                    attempted_questions=subj_attempted,
                    accuracy_pct=round((subj_correct / subj_attempted) * 100.0, 2) if subj_attempted else None,
                    mastered_concepts=subj_mastered,
                    total_core_concepts=subj_core_total,
                )
            )

    # Overall & practice accuracy (strictly evaluated answers only)
    total_attempted = sum(cb.attempted_count for cb in concept_breakdowns)
    total_correct = sum(cb.correct_count for cb in concept_breakdowns)
    overall_acc = round((total_correct / total_attempted) * 100.0, 2) if total_attempted else None

    practice_rows = db.execute(
        select(StudentAnswer.is_correct)
        .join(TestAttempt, StudentAnswer.attempt_id == TestAttempt.id)
        .where(
            StudentAnswer.student_id == student.id,
            TestAttempt.attempt_mode == "practice",
            StudentAnswer.is_correct.is_not(None),
        )
    ).all()
    practice_acc = (
        round((sum(1 for (c,) in practice_rows if c) / len(practice_rows)) * 100.0, 2)
        if practice_rows
        else None
    )

    sufficient = [cb for cb in concept_breakdowns if cb.is_sufficient_data]
    consistency_avg = (
        round(sum(cb.consistency_pct for cb in sufficient) / len(sufficient), 2)
        if sufficient
        else None
    )

    attempts = db.execute(
        select(TestAttempt, Test.title)
        .outerjoin(Test, TestAttempt.test_id == Test.id)
        .where(
            TestAttempt.student_id == student.id,
            TestAttempt.attempt_mode.in_(["weekly_test", "chapter_mastery"]),
            TestAttempt.status != "in_progress",
        )
        .order_by(TestAttempt.submitted_at.desc())
        .limit(10)
    ).all()
    test_history = [
        TestHistoryItemOut(
            attempt_id=att.id,
            title=t_title or ("Chapter Mastery Assessment" if att.attempt_mode == "chapter_mastery" else "Weekly Assessment"),
            attempt_mode=att.attempt_mode,
            total_score=float(att.total_score),
            max_score=float(att.max_score),
            accuracy_pct=float(att.accuracy_pct),
            status=att.status,
            submitted_at=att.submitted_at,
        )
        for att, t_title in attempts
    ]

    rev_rows = db.execute(
        select(RevisionSchedule, Concept.title)
        .join(Concept, RevisionSchedule.concept_id == Concept.id)
        .where(RevisionSchedule.student_id == student.id, RevisionSchedule.status == "pending")
        .order_by(RevisionSchedule.scheduled_for.asc())
    ).all()
    pending_revisions = [
        RevisionScheduleItemOut(
            id=rev.id,
            concept_id=rev.concept_id,
            concept_title=c_title,
            source_type=rev.source_type,
            scheduled_for=rev.scheduled_for,
            priority=rev.priority,
            status=rev.status,
            recommended_question_ids=[
                uuid.UUID(str(x)) for x in (rev.recommended_question_ids or [])
            ],
        )
        for rev, c_title in rev_rows
    ]

    trend_rows = db.execute(
        select(TestAttempt, Test.title)
        .outerjoin(Test, TestAttempt.test_id == Test.id)
        .where(
            TestAttempt.student_id == student.id,
            TestAttempt.status == "evaluated",
        )
        .order_by(TestAttempt.submitted_at.asc())
        .limit(20)
    ).all()
    attempt_trend = [
        AttemptTrendPointOut(
            label=t_title or ("Practice" if att.attempt_mode == "practice" else "Test"),
            accuracy_pct=float(att.accuracy_pct),
            attempt_mode=att.attempt_mode,
            recorded_at=att.submitted_at or att.started_at,
        )
        for att, t_title in trend_rows
    ]

    return StudentProgressOut(
        student_id=student.id,
        student_name=user.full_name if user else "Student",
        overall_accuracy_pct=overall_acc,
        practice_accuracy_pct=practice_acc,
        learning_consistency_pct=consistency_avg,
        total_questions_attempted=total_attempted,
        min_attempts_required=settings.min_attempts_for_classification,
        subject_performance=subject_perf_out,
        chapter_progress=chapter_prog_out,
        concept_mastery=concept_breakdowns,
        test_history=test_history,
        attempt_trend=attempt_trend,
        pending_revisions=pending_revisions,
    )


def get_student_weak_concepts(
    db: Session,
    student_id: uuid.UUID,
    settings: Settings,
    progress: Optional[StudentProgressOut] = None,
) -> WeakConceptsResponseOut:
    if progress is None:
        progress = get_student_progress(db, student_id, settings)
    recommender = RuleBasedQuestionRecommender()

    weak_items: List[WeakConceptDetailOut] = []
    insufficient_items: List[ConceptMasteryBreakdownOut] = []

    weak_cbs: List[ConceptMasteryBreakdownOut] = []
    for cb in progress.concept_mastery:
        if not cb.is_sufficient_data:
            if cb.attempted_count > 0:
                insufficient_items.append(cb)
            continue
        if cb.mastery_status not in ("requires_attention", "needs_improvement"):
            continue
        weak_cbs.append(cb)

    if weak_cbs:
        weak_concept_ids = [cb.concept_id for cb in weak_cbs]
        records_by_concept = _fetch_concept_attempt_records_batch(db, student_id, weak_concept_ids)

        incorrect_by_concept: Dict[uuid.UUID, List[IncorrectQuestionOut]] = {
            cid: [] for cid in weak_concept_ids
        }
        seen_q_by_concept: Dict[uuid.UUID, set] = {cid: set() for cid in weak_concept_ids}
        for q, ans_at in db.execute(
            select(Question, StudentAnswer.answered_at)
            .join(StudentAnswer, StudentAnswer.question_id == Question.id)
            .where(
                StudentAnswer.student_id == student_id,
                Question.concept_id.in_(weak_concept_ids),
                StudentAnswer.is_correct.is_(False),
            )
            .order_by(StudentAnswer.answered_at.desc())
        ).all():
            bucket = incorrect_by_concept[q.concept_id]
            seen = seen_q_by_concept[q.concept_id]
            if len(bucket) >= 5 or q.id in seen:
                continue
            seen.add(q.id)
            bucket.append(
                IncorrectQuestionOut(
                    question_id=q.id,
                    prompt=q.prompt,
                    difficulty=q.difficulty,
                    question_type=q.question_type,
                    explanation=q.explanation,
                    answered_at=ans_at,
                )
            )

        candidates_by_concept: Dict[uuid.UUID, List[Question]] = {
            cid: [] for cid in weak_concept_ids
        }
        for q in db.scalars(
            select(Question).where(
                Question.concept_id.in_(weak_concept_ids),
                Question.is_active.is_(True),
                Question.question_type.in_(["mcq", "numerical"]),
            )
        ).all():
            candidates_by_concept[q.concept_id].append(q)

        exp_map_by_concept: Dict[uuid.UUID, Dict[uuid.UUID, int]] = {
            cid: {} for cid in weak_concept_ids
        }
        for e in db.scalars(
            select(StudentQuestionExposure).where(
                StudentQuestionExposure.student_id == student_id,
                StudentQuestionExposure.concept_id.in_(weak_concept_ids),
            )
        ).all():
            if e.concept_id in exp_map_by_concept:
                exp_map_by_concept[e.concept_id][e.question_id] = int(e.exposure_count)

        rev_by_concept: Dict[uuid.UUID, date] = {}
        for rev in db.scalars(
            select(RevisionSchedule).where(
                RevisionSchedule.student_id == student_id,
                RevisionSchedule.concept_id.in_(weak_concept_ids),
                RevisionSchedule.status == "pending",
            )
        ).all():
            rev_by_concept.setdefault(rev.concept_id, rev.scheduled_for)

        for cb in weak_cbs:
            records = records_by_concept.get(cb.concept_id, [])
            candidates = candidates_by_concept.get(cb.concept_id, [])
            exp_map = exp_map_by_concept.get(cb.concept_id, {})
            rec_ids = recommender.select_questions(
                [
                    {
                        "id": q.id,
                        "difficulty": q.difficulty,
                        "question_type": q.question_type,
                        "exposure_count": exp_map.get(q.id, 0),
                    }
                    for q in candidates
                ],
                records,
                cb.mastery_status,
                limit=4,
            )
            q_lookup = {q.id: q for q in candidates}
            recommended = [
                RecommendedQuestionOut(
                    id=q_lookup[qid].id,
                    concept_id=q_lookup[qid].concept_id,
                    prompt=q_lookup[qid].prompt,
                    difficulty=q_lookup[qid].difficulty,
                    question_type=q_lookup[qid].question_type,
                )
                for qid in rec_ids
                if qid in q_lookup
            ]
            suggestion = (
                f"Review simple explanation and worked examples for {cb.concept_title}, then solve easier reinforcement questions."
                if cb.mastery_status == "requires_attention"
                else f"Revise quick notes and practice mixed medium variations for {cb.concept_title}."
            )
            weak_items.append(
                WeakConceptDetailOut(
                    concept_id=cb.concept_id,
                    concept_title=cb.concept_title,
                    subject_name=cb.subject_name,
                    chapter_title=cb.chapter_title,
                    metrics=cb,
                    incorrect_questions=incorrect_by_concept.get(cb.concept_id, []),
                    recommended_questions=recommended,
                    revision_suggestion=suggestion,
                    scheduled_revision_date=rev_by_concept.get(cb.concept_id),
                )
            )

    from app.services.chapter_mastery_service import select_cumulative_revision_candidates

    active_subject_ids = list(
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
    cumulative_items: List[CumulativeRevisionQuestionOut] = []
    if active_subject_ids:
        max_ch_by_subj = dict(
            db.execute(
                select(Chapter.subject_id, func.max(Chapter.chapter_number))
                .where(
                    Chapter.subject_id.in_(active_subject_ids),
                    Chapter.is_published.is_(True),
                    Chapter.is_active.is_(True),
                )
                .group_by(Chapter.subject_id)
            ).all()
        )
        raw_cands: List[Dict[str, Any]] = []
        for sid in active_subject_ids:
            max_ch = max_ch_by_subj.get(sid) or 0
            if max_ch >= 1:
                raw_cands.extend(
                    select_cumulative_revision_candidates(
                        db,
                        student_id,
                        sid,
                        current_chapter_number=int(max_ch) + 1,
                        limit=6,
                        practice_only=True,
                    )
                )
        raw_cands.sort(key=lambda c: (-float(c.get("priority_score", 0.0)), str(c["id"])))
        for c in raw_cands[:6]:
            q_obj: Question = c["question"]
            reason_parts = []
            if c.get("concept_mastery_status") in ("requires_attention", "needs_improvement"):
                reason_parts.append("Weak concept")
            if c.get("last_is_correct") is False:
                reason_parts.append("Previously missed")
            if int(c.get("exposure_count", 0)) == 0:
                reason_parts.append("Low exposure")
            if not reason_parts:
                reason_parts.append("Cumulative retention check")
            cumulative_items.append(
                CumulativeRevisionQuestionOut(
                    question_id=q_obj.id,
                    concept_id=c["concept_id"],
                    concept_title=c["concept_title"],
                    chapter_id=c["chapter_id"],
                    chapter_number=c["chapter_number"],
                    chapter_title=c["chapter_title"],
                    subject_id=c["subject_id"],
                    subject_name=c["subject_name"],
                    prompt=q_obj.prompt,
                    difficulty=q_obj.difficulty,
                    question_type=q_obj.question_type,
                    reason=" • ".join(reason_parts),
                )
            )

    return WeakConceptsResponseOut(
        min_attempts_required=settings.min_attempts_for_classification,
        weak_concepts=weak_items,
        insufficient_data_concepts=insufficient_items,
        cumulative_revision_questions=cumulative_items,
    )


def complete_revision(db: Session, user: User, revision_id: uuid.UUID) -> RevisionScheduleItemOut:
    student = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if student is None:
        raise HTTPException(status_code=403, detail="Student profile not linked.")
    rev = db.get(RevisionSchedule, revision_id)
    if rev is None:
        raise HTTPException(status_code=404, detail="Revision item not found.")
    if rev.student_id != student.id:
        raise HTTPException(status_code=403, detail="Cannot modify another student's revision schedule.")
    rev.status = "completed"
    db.commit()
    db.refresh(rev)
    c_title = db.scalar(select(Concept.title).where(Concept.id == rev.concept_id)) or ""
    return RevisionScheduleItemOut(
        id=rev.id,
        concept_id=rev.concept_id,
        concept_title=c_title,
        source_type=rev.source_type,
        scheduled_for=rev.scheduled_for,
        priority=rev.priority,
        status=rev.status,
        recommended_question_ids=[uuid.UUID(str(x)) for x in (rev.recommended_question_ids or [])],
    )


def get_teacher_student_analytics(
    db: Session, teacher_user: User, student_id: uuid.UUID, settings: Settings
) -> TeacherStudentAnalyticsOut:
    tp = db.scalar(select(TeacherProfile).where(TeacherProfile.user_id == teacher_user.id))
    if tp is None:
        raise HTTPException(status_code=403, detail="Teacher profile not linked.")
    assigned = db.scalar(
        select(TeacherStudentMapping).where(
            TeacherStudentMapping.teacher_id == tp.id,
            TeacherStudentMapping.student_id == student_id,
            TeacherStudentMapping.is_active.is_(True),
        )
    )
    if assigned is None:
        raise HTTPException(status_code=403, detail="Student is not assigned to you.")

    progress = get_student_progress(db, student_id, settings)
    return TeacherStudentAnalyticsOut(
        progress=progress,
        weak_concepts=get_student_weak_concepts(db, student_id, settings, progress=progress),
    )


def get_admin_analytics_overview(db: Session, settings: Settings) -> AdminAnalyticsOverviewOut:
    concept_rows = db.execute(
        select(Concept, Chapter.title, Subject.name)
        .join(Chapter, Concept.chapter_id == Chapter.id)
        .join(Subject, Chapter.subject_id == Subject.id)
        .where(
            Concept.is_active.is_(True),
            Concept.syllabus_status != "archived",
            Chapter.is_active.is_(True),
            Subject.is_active.is_(True),
        )
        .order_by(Subject.name.asc(), Chapter.chapter_number.asc(), Concept.order_index.asc())
    ).all()

    concept_analytics: List[AdminConceptAnalyticsOut] = []
    for c, ch_title, subj_name in concept_rows:
        perfs = list(
            db.scalars(
                select(ConceptPerformance).where(
                    ConceptPerformance.concept_id == c.id,
                    ConceptPerformance.attempted_count >= settings.min_attempts_for_classification,
                )
            ).all()
        )
        avg_acc = (
            round(sum(float(p.accuracy_pct) for p in perfs) / len(perfs), 2) if perfs else None
        )
        struggling = sum(
            1 for p in perfs if p.mastery_status in ("requires_attention", "needs_improvement")
        )
        concept_analytics.append(
            AdminConceptAnalyticsOut(
                concept_id=c.id,
                concept_title=c.title,
                chapter_title=ch_title,
                subject_name=subj_name,
                students_assessed=len(perfs),
                avg_accuracy_pct=avg_acc,
                students_struggling=struggling,
            )
        )

    student_rows = db.execute(
        select(StudentProfile, User.full_name, SchoolClass.name)
        .join(User, StudentProfile.user_id == User.id)
        .outerjoin(SchoolClass, StudentProfile.class_id == SchoolClass.id)
        .where(User.is_active.is_(True))
    ).all()

    attention_list: List[AdminStudentAttentionOut] = []
    for sp, s_name, c_name in student_rows:
        weak_cnt = (
            db.scalar(
                select(func.count(ConceptPerformance.id)).where(
                    ConceptPerformance.student_id == sp.id,
                    ConceptPerformance.mastery_status.in_(["requires_attention", "needs_improvement"]),
                )
            )
            or 0
        )
        if weak_cnt > 0:
            avg_s_acc = db.scalar(
                select(func.avg(ConceptPerformance.accuracy_pct)).where(
                    ConceptPerformance.student_id == sp.id,
                    ConceptPerformance.attempted_count > 0,
                )
            )
            attention_list.append(
                AdminStudentAttentionOut(
                    student_id=sp.id,
                    student_name=s_name,
                    class_name=c_name,
                    weak_concepts_count=weak_cnt,
                    overall_accuracy_pct=round(float(avg_s_acc), 2) if avg_s_acc is not None else None,
                )
            )

    subject_rows = db.execute(
        select(Subject, SchoolClass.name)
        .outerjoin(SchoolClass, Subject.class_id == SchoolClass.id)
        .where(Subject.is_active.is_(True))
        .order_by(Subject.name.asc())
    ).all()
    subject_analytics: List[AdminSubjectAnalyticsOut] = []
    for subj, cls_name in subject_rows:
        chapters_cnt = (
            db.scalar(
                select(func.count(Chapter.id)).where(
                    Chapter.subject_id == subj.id,
                    Chapter.is_active.is_(True),
                )
            )
            or 0
        )
        concepts_cnt = (
            db.scalar(
                select(func.count(Concept.id))
                .join(Chapter, Concept.chapter_id == Chapter.id)
                .where(
                    Chapter.subject_id == subj.id,
                    Chapter.is_active.is_(True),
                    Concept.is_active.is_(True),
                    Concept.syllabus_status != "archived",
                )
            )
            or 0
        )
        enrolled_cnt = (
            db.scalar(
                select(func.count(func.distinct(StudentSubjectMapping.student_id))).where(
                    StudentSubjectMapping.subject_id == subj.id,
                    StudentSubjectMapping.is_active.is_(True),
                )
            )
            or 0
        )
        subj_avg_acc = db.scalar(
            select(func.avg(ConceptPerformance.accuracy_pct))
            .join(Concept, ConceptPerformance.concept_id == Concept.id)
            .join(Chapter, Concept.chapter_id == Chapter.id)
            .where(
                Chapter.subject_id == subj.id,
                ConceptPerformance.attempted_count >= settings.min_attempts_for_classification,
            )
        )
        subject_analytics.append(
            AdminSubjectAnalyticsOut(
                subject_id=subj.id,
                subject_name=subj.name,
                subject_code=subj.code,
                class_name=cls_name,
                chapters_count=chapters_cnt,
                concepts_count=concepts_cnt,
                enrolled_students_count=enrolled_cnt,
                avg_accuracy_pct=round(float(subj_avg_acc), 2) if subj_avg_acc is not None else None,
            )
        )

    attention_list.sort(key=lambda x: x.weak_concepts_count, reverse=True)
    return AdminAnalyticsOverviewOut(
        concept_analytics=concept_analytics,
        students_requiring_attention=attention_list,
        subject_analytics=subject_analytics,
    )
