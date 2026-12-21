from datetime import datetime, timezone
import uuid
from typing import Any, Dict, List, Optional, Set

DIFFICULTY_ORDER_WEAK = {"easy": 0, "medium": 1, "hard": 2}
DIFFICULTY_ORDER_IMPROVING = {"medium": 0, "easy": 1, "hard": 2}

CONCEPT_WEAKNESS_BOOST = {
    "requires_attention": 45.0,
    "needs_improvement": 32.0,
    "developing": 16.0,
    "insufficient_data": 10.0,
    "strong": 0.0,
}


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


class RuleBasedQuestionRecommender:
    """Recommends diverse, non-repeating reinforcement and cumulative revision questions."""

    def select_questions(
        self,
        candidate_questions: List[Dict[str, Any]],
        recent_history: List[Dict[str, Any]],
        mastery_status: str,
        limit: int = 4,
    ) -> List[uuid.UUID]:
        # Never recommend practice for mastered or insufficient-data concepts
        if mastery_status in ("strong", "insufficient_data") or not candidate_questions:
            return []

        answered_ids = {h["question_id"] for h in recent_history}
        recent_correct_ids = {h["question_id"] for h in recent_history if h.get("is_correct") is True}
        last_question_id = recent_history[-1]["question_id"] if recent_history else None

        diff_rank = (
            DIFFICULTY_ORDER_WEAK
            if mastery_status == "requires_attention"
            else DIFFICULTY_ORDER_IMPROVING
        )

        # Tier 1: Completely unseen questions (avoid identical repetition)
        unseen = [q for q in candidate_questions if q["id"] not in answered_ids]
        # Tier 2: Previously incorrect (excluding the most recent question if alternatives exist)
        missed = [
            q
            for q in candidate_questions
            if q["id"] in answered_ids
            and q["id"] not in recent_correct_ids
            and q["id"] != last_question_id
        ]
        # Tier 3: Fallback any non-last question if pool is tiny
        fallback = [q for q in candidate_questions if q["id"] != last_question_id]

        def sort_key(q: Dict[str, Any]):
            return (
                int(q.get("exposure_count", 0)),
                diff_rank.get(str(q.get("difficulty", "medium")), 1),
                str(q.get("question_type", "")),
            )

        ordered_pool: List[Dict[str, Any]] = []
        seen_ids = set()
        for tier in (sorted(unseen, key=sort_key), sorted(missed, key=sort_key), sorted(fallback, key=sort_key)):
            for item in tier:
                if item["id"] not in seen_ids:
                    seen_ids.add(item["id"])
                    ordered_pool.append(item)

        # Promote question_type diversity (interleave mcq and numerical when available)
        selected: List[uuid.UUID] = []
        by_type: Dict[str, List[Dict[str, Any]]] = {}
        for q in ordered_pool:
            by_type.setdefault(str(q.get("question_type", "mcq")), []).append(q)

        while len(selected) < limit and any(by_type.values()):
            for qtype in list(by_type.keys()):
                bucket = by_type[qtype]
                if bucket and len(selected) < limit:
                    selected.append(bucket.pop(0)["id"])

        return selected

    def score_cumulative_revision_candidate(
        self,
        candidate: Dict[str, Any],
        now: datetime,
        prev_attempt_question_ids: Optional[Set[uuid.UUID]] = None,
    ) -> float:
        """
        Compute transparent adaptive revision priority score across:
        - weak concepts / declining accuracy
        - previous mistakes & repeated errors
        - forgotten / older completed chapters (chapter recency & distance)
        - low question exposure & avoiding immediate consecutive repetition
        """
        score = 0.0
        concept_status = str(candidate.get("concept_mastery_status", "insufficient_data"))
        score += CONCEPT_WEAKNESS_BOOST.get(concept_status, 10.0)

        recent_acc = candidate.get("concept_recent_accuracy_pct")
        if recent_acc is not None:
            score += max(0.0, 100.0 - float(recent_acc)) * 0.25

        # Previous mistakes on this specific question & concept error rate
        if candidate.get("last_is_correct") is False:
            score += 30.0
        incorrect_attempts = int(candidate.get("total_incorrect_attempts", 0))
        score += min(24.0, incorrect_attempts * 8.0)

        concept_att = int(candidate.get("concept_attempted_count", 0))
        concept_err = int(candidate.get("concept_incorrect_count", 0))
        if concept_att > 0:
            score += (concept_err / concept_att) * 15.0

        # Chapter recency (forgotten / unpracticed chapters) + older chapter reinforcement
        ch_last_practiced = _as_utc(candidate.get("chapter_last_practiced_at"))
        if ch_last_practiced is not None:
            days_unpracticed = max(0.0, (now - ch_last_practiced).total_seconds() / 86400.0)
            score += min(36.0, days_unpracticed * 0.6)
        else:
            score += 18.0

        ch_distance = max(1, int(candidate.get("chapter_distance", 1)))
        score += min(16.0, ch_distance * 4.0)

        # Low exposure & exposure recency
        exposure_count = int(candidate.get("exposure_count", 0))
        if exposure_count == 0:
            score += 35.0
        else:
            score += max(0.0, 20.0 - exposure_count * 5.0)

        last_exposed = _as_utc(candidate.get("last_exposed_at"))
        if last_exposed is not None:
            days_since_exp = max(0.0, (now - last_exposed).total_seconds() / 86400.0)
            score += min(12.0, days_since_exp * 0.4)

        if prev_attempt_question_ids and candidate["id"] in prev_attempt_question_ids:
            score -= 60.0

        return round(score, 4)

    def rank_cumulative_revision_candidates(
        self,
        candidates: List[Dict[str, Any]],
        limit: int,
        now: Optional[datetime] = None,
        prev_attempt_question_ids: Optional[Set[uuid.UUID]] = None,
    ) -> List[Dict[str, Any]]:
        if not candidates or limit <= 0:
            return []
        ref_now = _as_utc(now) or datetime.now(timezone.utc)
        scored = [
            {
                **c,
                "priority_score": self.score_cumulative_revision_candidate(
                    c, ref_now, prev_attempt_question_ids=prev_attempt_question_ids
                ),
            }
            for c in candidates
        ]
        scored.sort(
            key=lambda item: (
                -float(item["priority_score"]),
                int(item.get("exposure_count", 0)),
                str(item["id"]),
            )
        )

        # Pass 1: Spread selections across distinct concepts where scores are reasonably close
        top_score = float(scored[0]["priority_score"])
        chosen: List[Dict[str, Any]] = []
        used_ids: Set[uuid.UUID] = set()
        used_concepts: Set[uuid.UUID] = set()
        for item in scored:
            if len(chosen) >= limit:
                break
            cid = item["concept_id"]
            if cid not in used_concepts and float(item["priority_score"]) >= top_score - 25.0:
                chosen.append(item)
                used_ids.add(item["id"])
                used_concepts.add(cid)

        # Pass 2: Fill remaining slots purely by highest priority score
        for item in scored:
            if len(chosen) >= limit:
                break
            if item["id"] not in used_ids:
                chosen.append(item)
                used_ids.add(item["id"])

        return chosen
