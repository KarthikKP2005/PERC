from typing import Any, Dict, List, Protocol
import uuid


class MasteryEstimator(Protocol):
    """Modular interface for rule-based or future Bayesian Knowledge Tracing estimators."""

    def estimate_concept_mastery(self, attempt_records: List[Dict[str, Any]]) -> Dict[str, Any]: ...


class QuestionRecommender(Protocol):
    """Modular interface for rule-based or future IRT adaptive question recommenders."""

    def select_questions(
        self,
        candidate_questions: List[Dict[str, Any]],
        recent_history: List[Dict[str, Any]],
        mastery_status: str,
        limit: int = 4,
    ) -> List[uuid.UUID]: ...


class PerformancePredictor(Protocol):
    """Future Scikit-learn / XGBoost exam score predictor interface."""

    def predict_readiness(self, student_features: Dict[str, Any]) -> Dict[str, Any]: ...


class EducationalRAGAssistant(Protocol):
    """Future RAG educational assistant grounded in approved chapter content."""

    def answer_doubt(self, query: str, chapter_id: uuid.UUID) -> Dict[str, Any]: ...
