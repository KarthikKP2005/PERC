from dataclasses import dataclass
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from app.core.config import Settings

DIFFICULTY_WEIGHTS: Dict[str, float] = {
    "easy": 1.0,
    "medium": 1.25,
    "hard": 1.5,
}


@dataclass(frozen=True)
class ConceptMetrics:
    attempted_count: int
    correct_count: int
    incorrect_count: int
    raw_accuracy_pct: float
    difficulty_weighted_pct: float
    recent_accuracy_pct: float
    consistency_pct: float
    mastery_score: float
    avg_time_seconds: float
    mastery_status: str
    is_sufficient_data: bool


class RuleBasedMasteryCalculator:
    """Transparent multi-factor mastery calculator using Pandas and NumPy.

    Combines raw accuracy, difficulty weighting, exponential recency weighting,
    attempt count confidence, and sequence consistency while enforcing a strict
    minimum-attempts threshold before assigning a mastery band.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def classify_score(self, attempted_count: int, mastery_score: float) -> str:
        if attempted_count < self.settings.min_attempts_for_classification:
            return "insufficient_data"
        if mastery_score > self.settings.mastery_strong_min:
            return "strong"
        if mastery_score >= self.settings.mastery_developing_min:
            return "developing"
        if mastery_score >= self.settings.mastery_improvement_min:
            return "needs_improvement"
        return "requires_attention"

    def compute(self, attempt_records: List[Dict[str, Any]]) -> ConceptMetrics:
        """Compute multi-factor concept metrics from evaluated attempt records.

        Each record requires: is_correct (bool), difficulty (str),
        time_taken_seconds (int/float), answered_at (datetime).
        Ungraded subjective rows (is_correct is None) must be filtered out before calling.
        """
        evaluated = [r for r in attempt_records if r.get("is_correct") is not None]
        if not evaluated:
            return ConceptMetrics(
                attempted_count=0,
                correct_count=0,
                incorrect_count=0,
                raw_accuracy_pct=0.0,
                difficulty_weighted_pct=0.0,
                recent_accuracy_pct=0.0,
                consistency_pct=0.0,
                mastery_score=0.0,
                avg_time_seconds=0.0,
                mastery_status="insufficient_data",
                is_sufficient_data=False,
            )

        df = pd.DataFrame(evaluated)
        if "answered_at" in df.columns:
            df = df.sort_values("answered_at", kind="mergesort").reset_index(drop=True)

        correct_arr = df["is_correct"].astype(float).to_numpy()
        n = len(correct_arr)
        correct_count = int(correct_arr.sum())
        incorrect_count = n - correct_count
        raw_accuracy = float(np.mean(correct_arr) * 100.0)

        diff_weights = (
            df["difficulty"]
            .map(lambda d: DIFFICULTY_WEIGHTS.get(str(d), 1.0))
            .astype(float)
            .to_numpy()
        )
        difficulty_weighted = float(np.average(correct_arr, weights=diff_weights) * 100.0)

        # Exponential recency weights: newer attempts weigh more than older attempts
        recency_weights = np.exp(np.linspace(-1.2, 0.0, n))
        recent_accuracy = float(np.average(correct_arr, weights=recency_weights) * 100.0)

        # Sequence consistency: penalizes oscillating (1,0,1,0) or collapsing (1,1,1,0,0,0)
        # patterns without unfairly penalizing an upward improving transition (0,0,0,1,1,1).
        if n < 2:
            consistency = raw_accuracy
        else:
            half = max(1, n // 2)
            first_half_acc = float(np.mean(correct_arr[:half]))
            second_half_acc = float(np.mean(correct_arr[half:]))
            drop_penalty = max(0.0, first_half_acc - second_half_acc)
            # Only penalize downward transitions (correct -> incorrect) and repeated flips
            down_flips = float(np.mean(np.maximum(0.0, -np.diff(correct_arr))))
            if second_half_acc > first_half_acc:
                stability = max(0.0, 1.0 - 0.30 * down_flips)
            else:
                transitions = float(np.mean(np.abs(np.diff(correct_arr))))
                stability = max(0.0, 1.0 - (0.45 * transitions + 0.55 * drop_penalty))
            consistency = stability * 100.0

        composite = (
            0.35 * raw_accuracy
            + 0.25 * difficulty_weighted
            + 0.30 * recent_accuracy
            + 0.10 * consistency
        )

        min_req = max(1, self.settings.min_attempts_for_classification)
        is_sufficient = n >= min_req
        if is_sufficient:
            extra_span = max(1, min_req)
            confidence = 0.90 + 0.10 * min(1.0, (n - min_req) / float(extra_span))
            mastery_score = round(min(100.0, composite * confidence), 2)
        else:
            mastery_score = round(composite, 2)

        avg_time = float(np.mean(df["time_taken_seconds"].fillna(0).astype(float).to_numpy()))
        mastery_status = self.classify_score(n, mastery_score)

        return ConceptMetrics(
            attempted_count=n,
            correct_count=correct_count,
            incorrect_count=incorrect_count,
            raw_accuracy_pct=round(raw_accuracy, 2),
            difficulty_weighted_pct=round(difficulty_weighted, 2),
            recent_accuracy_pct=round(recent_accuracy, 2),
            consistency_pct=round(consistency, 2),
            mastery_score=mastery_score,
            avg_time_seconds=round(avg_time, 2),
            mastery_status=mastery_status,
            is_sufficient_data=is_sufficient,
        )
