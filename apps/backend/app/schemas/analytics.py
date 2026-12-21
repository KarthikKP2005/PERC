import uuid
from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel


class ConceptMasteryBreakdownOut(BaseModel):
    concept_id: uuid.UUID
    concept_title: str
    chapter_id: uuid.UUID
    chapter_title: str
    subject_id: uuid.UUID
    subject_name: str
    syllabus_status: str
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


class SubjectPerformanceOut(BaseModel):
    subject_id: uuid.UUID
    subject_name: str
    attempted_questions: int
    accuracy_pct: Optional[float] = None
    mastered_concepts: int
    total_core_concepts: int


class ChapterProgressOut(BaseModel):
    chapter_id: uuid.UUID
    chapter_title: str
    subject_name: str
    total_core_concepts: int
    mastered_concepts: int
    student_mastery_pct: float
    teaching_completed_concepts: int
    teaching_completion_pct: float
    is_unlocked: bool = True
    is_passed: bool = False
    chapter_mastery_pct: float = 0.0


class TestHistoryItemOut(BaseModel):
    attempt_id: uuid.UUID
    title: str
    attempt_mode: str
    total_score: float
    max_score: float
    accuracy_pct: float
    status: str
    submitted_at: Optional[datetime] = None


class AttemptTrendPointOut(BaseModel):
    label: str
    accuracy_pct: float
    attempt_mode: str
    recorded_at: datetime


class RevisionScheduleItemOut(BaseModel):
    id: uuid.UUID
    concept_id: uuid.UUID
    concept_title: str
    source_type: str
    scheduled_for: date
    priority: str
    status: str
    recommended_question_ids: List[uuid.UUID]


class StudentProgressOut(BaseModel):
    student_id: uuid.UUID
    student_name: str
    overall_accuracy_pct: Optional[float] = None
    practice_accuracy_pct: Optional[float] = None
    learning_consistency_pct: Optional[float] = None
    total_questions_attempted: int
    min_attempts_required: int
    subject_performance: List[SubjectPerformanceOut]
    chapter_progress: List[ChapterProgressOut]
    concept_mastery: List[ConceptMasteryBreakdownOut]
    test_history: List[TestHistoryItemOut]
    attempt_trend: List[AttemptTrendPointOut] = []
    pending_revisions: List[RevisionScheduleItemOut]


class IncorrectQuestionOut(BaseModel):
    question_id: uuid.UUID
    prompt: str
    difficulty: str
    question_type: str
    explanation: str
    answered_at: datetime


class RecommendedQuestionOut(BaseModel):
    id: uuid.UUID
    concept_id: uuid.UUID
    prompt: str
    difficulty: str
    question_type: str


class WeakConceptDetailOut(BaseModel):
    concept_id: uuid.UUID
    concept_title: str
    subject_name: str
    chapter_title: str
    metrics: ConceptMasteryBreakdownOut
    incorrect_questions: List[IncorrectQuestionOut]
    recommended_questions: List[RecommendedQuestionOut]
    revision_suggestion: str
    scheduled_revision_date: Optional[date] = None


class CumulativeRevisionQuestionOut(BaseModel):
    question_id: uuid.UUID
    concept_id: uuid.UUID
    concept_title: str
    chapter_id: uuid.UUID
    chapter_number: int
    chapter_title: str
    subject_id: uuid.UUID
    subject_name: str
    prompt: str
    difficulty: str
    question_type: str
    reason: str


class WeakConceptsResponseOut(BaseModel):
    min_attempts_required: int
    weak_concepts: List[WeakConceptDetailOut]
    insufficient_data_concepts: List[ConceptMasteryBreakdownOut]
    cumulative_revision_questions: List[CumulativeRevisionQuestionOut] = []


class TeacherStudentAnalyticsOut(BaseModel):
    progress: StudentProgressOut
    weak_concepts: WeakConceptsResponseOut


class AdminConceptAnalyticsOut(BaseModel):
    concept_id: uuid.UUID
    concept_title: str
    chapter_title: str
    subject_name: str
    students_assessed: int
    avg_accuracy_pct: Optional[float] = None
    students_struggling: int


class AdminStudentAttentionOut(BaseModel):
    student_id: uuid.UUID
    student_name: str
    class_name: Optional[str] = None
    weak_concepts_count: int
    overall_accuracy_pct: Optional[float] = None


class AdminSubjectAnalyticsOut(BaseModel):
    subject_id: uuid.UUID
    subject_name: str
    subject_code: str
    class_name: Optional[str] = None
    chapters_count: int = 0
    concepts_count: int = 0
    enrolled_students_count: int = 0
    avg_accuracy_pct: Optional[float] = None


class AdminAnalyticsOverviewOut(BaseModel):
    concept_analytics: List[AdminConceptAnalyticsOut]
    students_requiring_attention: List[AdminStudentAttentionOut]
    subject_analytics: List[AdminSubjectAnalyticsOut] = []
