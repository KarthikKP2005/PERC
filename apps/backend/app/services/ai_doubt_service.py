from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import (
    AIDoubtMessage,
    AIDoubtSession,
    Chapter,
    Concept,
    LearningMaterial,
    SchoolClass,
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    User,
)
from app.schemas.ai_doubt import (
    AdminAIAnalyticsOut,
    AdminAIChapterUsageOut,
    AdminAISubjectUsageOut,
    AIDoubtEscalateIn,
    AIDoubtMessageCreateIn,
    AIDoubtMessageOut,
    AIDoubtSendMessageOut,
    AIDoubtSessionCreateIn,
    AIDoubtSessionDetailOut,
    AIDoubtSessionSummaryOut,
)
from app.schemas.engagement import TopicDoubtCreateIn, TopicDoubtOut
from app.services import engagement_service
from app.services.chapter_mastery_service import DEFAULT_PASSING_THRESHOLD_PCT, require_chapter_unlocked
from app.services.gemini_service import (
    AIDoubtProvider,
    GeminiProviderError,
    build_cbse_tutor_system_prompt,
)

# Approximate Gemini 2.5 Flash public reference rates ($0.15 / 1M input, $0.60 / 1M output)
_EST_PROMPT_USD_PER_M = 0.15
_EST_CANDIDATE_USD_PER_M = 0.60
_SUPPORTED_SUBJECT_CODES = {"MATH-10", "SCI-10"}
_SUPPORTED_SUBJECT_NAMES = {"mathematics", "math", "science"}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _require_student(db: Session, user: User) -> StudentProfile:
    student = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if student is None:
        raise HTTPException(status_code=403, detail="Student profile not linked.")
    return student


def _verify_class10_math_science_access(
    db: Session,
    student: StudentProfile,
    subject_id: uuid.UUID,
    chapter_id: Optional[uuid.UUID] = None,
    concept_id: Optional[uuid.UUID] = None,
) -> Tuple[SchoolClass, Subject, Optional[Chapter], Optional[Concept]]:
    school_class = db.get(SchoolClass, student.class_id) if student.class_id else None
    if school_class is None or "10" not in school_class.name:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="AI Doubt Session is currently enabled only for CBSE Class 10 students.",
        )

    subject = db.get(Subject, subject_id)
    if subject is None or not subject.is_active:
        raise HTTPException(status_code=404, detail="Subject not found.")

    enrolled = db.scalar(
        select(StudentSubjectMapping.id).where(
            StudentSubjectMapping.student_id == student.id,
            StudentSubjectMapping.subject_id == subject.id,
            StudentSubjectMapping.is_active.is_(True),
        )
    )
    if enrolled is None:
        raise HTTPException(status_code=403, detail="You are not enrolled in this subject.")

    if (
        subject.code.upper() not in _SUPPORTED_SUBJECT_CODES
        and subject.name.strip().lower() not in _SUPPORTED_SUBJECT_NAMES
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="AI Doubt Session initially supports CBSE Class 10 Mathematics and Science only.",
        )

    chapter: Optional[Chapter] = None
    if chapter_id is not None:
        chapter = db.get(Chapter, chapter_id)
        if chapter is None or not chapter.is_active or not chapter.is_published:
            raise HTTPException(status_code=404, detail="Chapter is not published.")
        if chapter.subject_id != subject.id:
            raise HTTPException(status_code=400, detail="Chapter does not belong to the selected subject.")

    concept: Optional[Concept] = None
    if concept_id is not None:
        concept = db.get(Concept, concept_id)
        if concept is None or not concept.is_active:
            raise HTTPException(status_code=404, detail="Concept not found.")
        parent_chapter = db.get(Chapter, concept.chapter_id)
        if parent_chapter is None or not parent_chapter.is_active or not parent_chapter.is_published:
            raise HTTPException(status_code=404, detail="Concept chapter is not published.")
        if parent_chapter.subject_id != subject.id:
            raise HTTPException(status_code=400, detail="Concept does not belong to the selected subject.")
        if chapter is not None and concept.chapter_id != chapter.id:
            raise HTTPException(status_code=400, detail="Concept does not belong to the selected chapter.")
        if chapter is None:
            chapter = parent_chapter

    return school_class, subject, chapter, concept


def _build_suggested_prompts(
    subject_name: str,
    chapter_title: Optional[str],
    concept_title: Optional[str],
) -> List[str]:
    topic = concept_title or chapter_title or subject_name
    return [
        f"Explain {topic} in simpler terms with an example.",
        f"Give me a step-by-step solution approach for {topic}.",
        f"Don't give the full answer yet — give me hints to solve a {topic} problem.",
        f"Quiz me with 2 short Class 10 questions on {topic}.",
    ]


def _serialize_session_summary(
    db: Session,
    session: AIDoubtSession,
    msg_count: Optional[int] = None,
) -> AIDoubtSessionSummaryOut:
    subject = db.get(Subject, session.subject_id)
    chapter = db.get(Chapter, session.chapter_id) if session.chapter_id else None
    concept = db.get(Concept, session.concept_id) if session.concept_id else None
    if msg_count is None:
        msg_count = (
            db.scalar(
                select(func.count(AIDoubtMessage.id)).where(
                    AIDoubtMessage.session_id == session.id,
                    AIDoubtMessage.status == "ok",
                )
            )
            or 0
        )
    return AIDoubtSessionSummaryOut(
        id=session.id,
        title=session.title,
        subject_id=session.subject_id,
        subject_name=subject.name if subject else "Subject",
        chapter_id=session.chapter_id,
        chapter_title=chapter.title if chapter else None,
        concept_id=session.concept_id,
        concept_title=concept.title if concept else None,
        message_count=int(msg_count),
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


def _get_owned_session(db: Session, student: StudentProfile, session_id: uuid.UUID) -> AIDoubtSession:
    session = db.get(AIDoubtSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="AI Doubt session not found.")
    if session.student_id != student.id:
        raise HTTPException(status_code=403, detail="You do not have access to this AI Doubt session.")
    return session


def _collect_grounding_notes(
    db: Session,
    subject: Subject,
    chapter: Optional[Chapter],
    concept: Optional[Concept],
) -> str:
    snippets: List[str] = []
    if chapter is not None:
        if chapter.glimpse:
            snippets.append(f"Chapter Overview ({chapter.title}): {chapter.glimpse[:500]}")
        if chapter.learning_objectives:
            objs = "; ".join(str(x) for x in chapter.learning_objectives[:5])
            snippets.append(f"Learning Objectives: {objs[:400]}")

    if concept is not None:
        if concept.simple_explanation:
            snippets.append(f"Simple Explanation ({concept.title}): {concept.simple_explanation[:600]}")
        if concept.detailed_explanation:
            snippets.append(f"Detailed Explanation: {concept.detailed_explanation[:900]}")
        if concept.formulas_definitions:
            formula_strs = [
                f"{item.get('label', 'Item')}: {item.get('expression', '')}"
                if isinstance(item, dict)
                else str(item)
                for item in concept.formulas_definitions[:6]
            ]
            snippets.append("Key Formulas/Definitions: " + "; ".join(formula_strs)[:500])
        if concept.quick_revision_notes:
            snippets.append(f"Quick Revision Notes: {concept.quick_revision_notes[:500]}")
    elif chapter is not None:
        concepts = list(
            db.scalars(
                select(Concept)
                .where(Concept.chapter_id == chapter.id, Concept.is_active.is_(True))
                .order_by(Concept.order_index.asc())
                .limit(6)
            ).all()
        )
        if concepts:
            snippets.append(
                "Published Chapter Concepts: "
                + "; ".join(f"{c.order_index}. {c.title}" for c in concepts)
            )

    if chapter is not None:
        mat_stmt = select(LearningMaterial).where(
            LearningMaterial.chapter_id == chapter.id,
            LearningMaterial.is_published.is_(True),
            LearningMaterial.content_body.is_not(None),
        )
        if concept is not None:
            mat_stmt = mat_stmt.where(
                (LearningMaterial.concept_id == concept.id) | (LearningMaterial.concept_id.is_(None))
            )
        mats = list(db.scalars(mat_stmt.limit(2)).all())
        for m in mats:
            if m.content_body:
                snippets.append(f"Teacher Note ({m.title}): {m.content_body[:400]}")

    return "\n".join(snippets)


def create_ai_session(
    db: Session, user: User, payload: AIDoubtSessionCreateIn
) -> AIDoubtSessionDetailOut:
    student = _require_student(db, user)
    _, subject, chapter, concept = _verify_class10_math_science_access(
        db, student, payload.subject_id, payload.chapter_id, payload.concept_id
    )
    if chapter is not None:
        require_chapter_unlocked(db, student.id, chapter.id, DEFAULT_PASSING_THRESHOLD_PCT)

    default_title = (
        payload.title.strip()
        if payload.title and payload.title.strip()
        else (
            f"{concept.title} Doubt"
            if concept
            else f"{chapter.title} Doubt"
            if chapter
            else f"{subject.name} AI Doubt"
        )
    )
    session = AIDoubtSession(
        student_id=student.id,
        title=default_title[:200],
        subject_id=subject.id,
        chapter_id=chapter.id if chapter else None,
        concept_id=concept.id if concept else None,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    summary = _serialize_session_summary(db, session, msg_count=0)
    return AIDoubtSessionDetailOut(
        session=summary,
        messages=[],
        suggested_prompts=_build_suggested_prompts(
            summary.subject_name, summary.chapter_title, summary.concept_title
        ),
    )


def list_ai_sessions(db: Session, user: User) -> List[AIDoubtSessionSummaryOut]:
    student = _require_student(db, user)
    sessions = list(
        db.scalars(
            select(AIDoubtSession)
            .where(AIDoubtSession.student_id == student.id)
            .order_by(AIDoubtSession.updated_at.desc())
            .limit(30)
        ).all()
    )
    if not sessions:
        return []

    sess_ids = [s.id for s in sessions]
    subj_ids = {s.subject_id for s in sessions}
    chap_ids = {s.chapter_id for s in sessions if s.chapter_id}
    con_ids = {s.concept_id for s in sessions if s.concept_id}

    subj_map = dict(db.execute(select(Subject.id, Subject.name).where(Subject.id.in_(subj_ids))).all())
    chap_map = (
        dict(db.execute(select(Chapter.id, Chapter.title).where(Chapter.id.in_(chap_ids))).all())
        if chap_ids
        else {}
    )
    con_map = (
        dict(db.execute(select(Concept.id, Concept.title).where(Concept.id.in_(con_ids))).all())
        if con_ids
        else {}
    )
    counts = dict(
        db.execute(
            select(AIDoubtMessage.session_id, func.count(AIDoubtMessage.id))
            .where(AIDoubtMessage.session_id.in_(sess_ids), AIDoubtMessage.status == "ok")
            .group_by(AIDoubtMessage.session_id)
        ).all()
    )

    return [
        AIDoubtSessionSummaryOut(
            id=s.id,
            title=s.title,
            subject_id=s.subject_id,
            subject_name=subj_map.get(s.subject_id, "Subject"),
            chapter_id=s.chapter_id,
            chapter_title=chap_map.get(s.chapter_id) if s.chapter_id else None,
            concept_id=s.concept_id,
            concept_title=con_map.get(s.concept_id) if s.concept_id else None,
            message_count=int(counts.get(s.id, 0)),
            created_at=s.created_at,
            updated_at=s.updated_at,
        )
        for s in sessions
    ]


def get_ai_session_detail(
    db: Session, user: User, session_id: uuid.UUID
) -> AIDoubtSessionDetailOut:
    student = _require_student(db, user)
    session = _get_owned_session(db, student, session_id)
    messages = list(
        db.scalars(
            select(AIDoubtMessage)
            .where(AIDoubtMessage.session_id == session.id, AIDoubtMessage.status == "ok")
            .order_by(AIDoubtMessage.created_at.asc())
        ).all()
    )
    summary = _serialize_session_summary(db, session, msg_count=len(messages))
    return AIDoubtSessionDetailOut(
        session=summary,
        messages=[AIDoubtMessageOut.model_validate(m) for m in messages],
        suggested_prompts=_build_suggested_prompts(
            summary.subject_name, summary.chapter_title, summary.concept_title
        ),
    )


def delete_ai_session(db: Session, user: User, session_id: uuid.UUID) -> None:
    student = _require_student(db, user)
    session = _get_owned_session(db, student, session_id)
    db.delete(session)
    db.commit()


def send_ai_doubt_message(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    payload: AIDoubtMessageCreateIn,
    settings: Settings,
    provider: AIDoubtProvider,
) -> AIDoubtSendMessageOut:
    student = _require_student(db, user)
    session = _get_owned_session(db, student, session_id)
    school_class, subject, chapter, concept = _verify_class10_math_science_access(
        db, student, session.subject_id, session.chapter_id, session.concept_id
    )

    clean_text = payload.message.strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    if len(clean_text) > settings.ai_doubt_max_message_length:
        raise HTTPException(
            status_code=400,
            detail=f"Message exceeds maximum length of {settings.ai_doubt_max_message_length} characters.",
        )

    # Per-student rolling 1-hour rate limit
    window_start = _utcnow() - timedelta(hours=1)
    recent_count = (
        db.scalar(
            select(func.count(AIDoubtMessage.id))
            .join(AIDoubtSession, AIDoubtMessage.session_id == AIDoubtSession.id)
            .where(
                AIDoubtSession.student_id == student.id,
                AIDoubtMessage.role == "student",
                AIDoubtMessage.status == "ok",
                AIDoubtMessage.created_at >= window_start,
            )
        )
        or 0
    )
    if recent_count >= settings.ai_doubt_rate_limit_per_hour:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Hourly AI Doubt limit ({settings.ai_doubt_rate_limit_per_hour} messages/hour) reached. Try again later or escalate to your teacher.",
        )

    # Load bounded prior context BEFORE inserting current student message
    max_ctx = max(0, int(settings.ai_doubt_max_context_messages))
    prior_rows = list(
        db.scalars(
            select(AIDoubtMessage)
            .where(
                AIDoubtMessage.session_id == session.id,
                AIDoubtMessage.status == "ok",
                AIDoubtMessage.role.in_(["student", "assistant"]),
            )
            .order_by(AIDoubtMessage.created_at.desc())
            .limit(max_ctx)
        ).all()
    )
    prior_rows.reverse()
    history = [{"role": r.role, "message": r.message} for r in prior_rows]

    grounding = _collect_grounding_notes(db, subject, chapter, concept)
    system_instruction = build_cbse_tutor_system_prompt(
        class_name=f"{school_class.board} {school_class.name}",
        subject_name=subject.name,
        chapter_title=chapter.title if chapter else None,
        concept_title=concept.title if concept else None,
        grounding_notes=grounding,
    )

    try:
        ai_res = provider.generate_reply(
            system_instruction=system_instruction,
            history=history,
            user_message=clean_text,
        )
    except GeminiProviderError as exc:
        db.add(
            AIDoubtMessage(
                session_id=session.id,
                role="system",
                message=f"[AI Tutor unavailable: {exc.error_category}]",
                model=settings.gemini_model,
                token_usage={},
                status="error",
                error_category=exc.error_category,
            )
        )
        session.updated_at = _utcnow()
        db.commit()
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    now = _utcnow()
    stu_msg = AIDoubtMessage(
        session_id=session.id,
        role="student",
        message=clean_text,
        status="ok",
        created_at=now,
    )
    ai_msg = AIDoubtMessage(
        session_id=session.id,
        role="assistant",
        message=ai_res.text,
        model=ai_res.model,
        token_usage=ai_res.token_usage,
        status="ok",
        created_at=now + timedelta(milliseconds=1),
    )
    db.add(stu_msg)
    db.add(ai_msg)

    # Set a descriptive session title from the first question if still generic
    if not prior_rows and session.title.endswith("Doubt"):
        snippet = clean_text.replace("\n", " ").strip()[:60]
        if snippet:
            session.title = snippet + ("..." if len(clean_text) > 60 else "")
    session.updated_at = _utcnow()

    db.commit()
    db.refresh(stu_msg)
    db.refresh(ai_msg)

    remaining = max(0, settings.ai_doubt_rate_limit_per_hour - (int(recent_count) + 1))
    return AIDoubtSendMessageOut(
        session_id=session.id,
        session_title=session.title,
        student_message=AIDoubtMessageOut.model_validate(stu_msg),
        assistant_message=AIDoubtMessageOut.model_validate(ai_msg),
        rate_limit_remaining=remaining,
    )


def escalate_session_to_teacher(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    payload: AIDoubtEscalateIn,
    settings: Settings,
) -> TopicDoubtOut:
    student = _require_student(db, user)
    session = _get_owned_session(db, student, session_id)

    target_concept_id = payload.concept_id or session.concept_id
    if payload.concept_id is not None:
        explicit_con = db.get(Concept, payload.concept_id)
        explicit_ch = db.get(Chapter, explicit_con.chapter_id) if explicit_con else None
        if explicit_con is None or explicit_ch is None or explicit_ch.subject_id != session.subject_id:
            raise HTTPException(
                status_code=400,
                detail="Escalation concept does not belong to this AI doubt session's subject.",
            )
        if session.chapter_id is not None and explicit_ch.id != session.chapter_id:
            raise HTTPException(
                status_code=400,
                detail="Escalation concept does not belong to this AI doubt session's chapter.",
            )
    if target_concept_id is None and session.chapter_id is not None:
        first_con = db.scalar(
            select(Concept.id)
            .where(Concept.chapter_id == session.chapter_id, Concept.is_active.is_(True))
            .order_by(Concept.order_index.asc())
        )
        target_concept_id = first_con
    if target_concept_id is None:
        first_subj_con = db.scalar(
            select(Concept.id)
            .join(Chapter, Concept.chapter_id == Chapter.id)
            .where(
                Chapter.subject_id == session.subject_id,
                Chapter.is_published.is_(True),
                Chapter.is_active.is_(True),
                Concept.is_active.is_(True),
            )
            .order_by(Chapter.chapter_number.asc(), Concept.order_index.asc())
        )
        target_concept_id = first_subj_con

    if target_concept_id is None:
        raise HTTPException(
            status_code=400,
            detail="No published topic concept is available under this subject to escalate to a teacher.",
        )

    return engagement_service.create_student_doubt(
        db,
        user,
        TopicDoubtCreateIn(concept_id=target_concept_id, doubt_text=payload.doubt_text),
        settings,
        origin_type="ai_escalation",
        ai_session_id=session.id,
        escalated_at=_utcnow(),
    )


def get_admin_ai_analytics(db: Session) -> AdminAIAnalyticsOut:
    sessions = list(db.scalars(select(AIDoubtSession)).all())
    messages = list(db.scalars(select(AIDoubtMessage)).all())

    subj_map = dict(db.execute(select(Subject.id, Subject.name)).all())
    chap_map = dict(db.execute(select(Chapter.id, Chapter.title)).all())

    sess_by_id = {s.id: s for s in sessions}
    stu_count = sum(1 for m in messages if m.status == "ok" and m.role == "student")
    asst_count = sum(1 for m in messages if m.status == "ok" and m.role == "assistant")
    err_msgs = [m for m in messages if m.status == "error"]
    err_breakdown: Dict[str, int] = {}
    quota_failures = 0
    for em in err_msgs:
        cat = em.error_category or "unknown"
        err_breakdown[cat] = err_breakdown.get(cat, 0) + 1
        if cat in ("quota_exceeded", "rate_limited"):
            quota_failures += 1

    prompt_tokens = 0
    cand_tokens = 0
    total_tokens = 0
    for m in messages:
        tu = m.token_usage or {}
        p_t = int(tu.get("prompt_tokens") or 0)
        c_t = int(tu.get("candidates_tokens") or 0)
        t_t = int(tu.get("total_tokens") or (p_t + c_t))
        prompt_tokens += p_t
        cand_tokens += c_t
        total_tokens += t_t

    est_cost = round(
        (prompt_tokens / 1_000_000.0) * _EST_PROMPT_USD_PER_M
        + (cand_tokens / 1_000_000.0) * _EST_CANDIDATE_USD_PER_M,
        6,
    )

    subj_sessions: Dict[uuid.UUID, int] = {}
    chap_sessions: Dict[Tuple[uuid.UUID, Optional[uuid.UUID]], int] = {}
    for s in sessions:
        subj_sessions[s.subject_id] = subj_sessions.get(s.subject_id, 0) + 1
        chap_sessions[(s.subject_id, s.chapter_id)] = (
            chap_sessions.get((s.subject_id, s.chapter_id), 0) + 1
        )

    subj_msgs: Dict[uuid.UUID, int] = {}
    chap_msgs: Dict[Tuple[uuid.UUID, Optional[uuid.UUID]], int] = {}
    for m in messages:
        if m.status != "ok":
            continue
        sess = sess_by_id.get(m.session_id)
        if not sess:
            continue
        subj_msgs[sess.subject_id] = subj_msgs.get(sess.subject_id, 0) + 1
        chap_msgs[(sess.subject_id, sess.chapter_id)] = (
            chap_msgs.get((sess.subject_id, sess.chapter_id), 0) + 1
        )

    usage_by_subject = [
        AdminAISubjectUsageOut(
            subject_id=sid,
            subject_name=subj_map.get(sid, "Subject"),
            sessions_count=cnt,
            messages_count=subj_msgs.get(sid, 0),
        )
        for sid, cnt in sorted(subj_sessions.items(), key=lambda kv: kv[1], reverse=True)
    ]
    usage_by_chapter = [
        AdminAIChapterUsageOut(
            chapter_id=cid,
            chapter_title=chap_map.get(cid, "General Subject Doubt") if cid else "General Subject Doubt",
            subject_name=subj_map.get(sid, "Subject"),
            sessions_count=cnt,
            messages_count=chap_msgs.get((sid, cid), 0),
        )
        for (sid, cid), cnt in sorted(chap_sessions.items(), key=lambda kv: kv[1], reverse=True)
    ]

    return AdminAIAnalyticsOut(
        total_sessions=len(sessions),
        total_messages=stu_count + asst_count,
        student_messages=stu_count,
        assistant_messages=asst_count,
        api_errors_count=len(err_msgs),
        quota_failures_count=quota_failures,
        error_breakdown=err_breakdown,
        total_prompt_tokens=prompt_tokens,
        total_candidates_tokens=cand_tokens,
        total_tokens=total_tokens,
        estimated_cost_usd=est_cost,
        usage_by_subject=usage_by_subject,
        usage_by_chapter=usage_by_chapter,
    )
