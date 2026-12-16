import uuid
from typing import Any, Dict, List

DIFFICULTY_ORDER_WEAK = {"easy": 0, "medium": 1, "hard": 2}
DIFFICULTY_ORDER_IMPROVING = {"medium": 0, "easy": 1, "hard": 2}


class RuleBasedQuestionRecommender:
    """Recommends diverse, non-repeating reinforcement questions for weak concepts."""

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
            return (diff_rank.get(str(q.get("difficulty", "medium")), 1), str(q.get("question_type", "")))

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
