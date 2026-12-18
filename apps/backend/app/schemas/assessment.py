import uuid
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


QuestionType = Literal["mcq", "numerical", "subjective"]
DifficultyLevel = Literal["easy", "medium", "hard"]
TestType = Literal["weekly", "practice", "diagnostic"]
TestStatus = Literal["draft", "published", "closed"]


# ------------------------------------------------------------------------------
# Question Bank DTOs
# ------------------------------------------------------------------------------
class QuestionOptionIn(BaseModel):
    option_label: str = Field(min_length=1, max_length=10)
    option_text: str = Field(min_length=1)
    is_correct: bool = False
    order_index: int = Field(default=1, ge=1)


class QuestionOptionPublicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    option_label: str
    option_text: str
    order_index: int


class QuestionOptionStaffOut(QuestionOptionPublicOut):
    is_correct: bool


class QuestionCreate(BaseModel):
    concept_id: uuid.UUID
    question_type: QuestionType
    difficulty: DifficultyLevel
    prompt: str = Field(min_length=5)
    correct_answer: dict[str, Any] = Field(default_factory=dict)
    numeric_tolerance: Optional[float] = Field(default=0.01, ge=0)
    explanation: str = ""
    marks: float = Field(default=1.0, gt=0)
    options: List[QuestionOptionIn] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_by_type(self) -> "QuestionCreate":
        if self.question_type == "mcq":
            if len(self.options) < 2:
                raise ValueError("MCQ questions must provide at least 2 options.")
            correct_count = sum(1 for opt in self.options if opt.is_correct)
            if correct_count != 1:
                raise ValueError("MCQ questions must have exactly 1 correct option.")
        elif self.question_type == "numerical":
            if "value" not in self.correct_answer:
                raise ValueError("Numerical questions must include correct_answer['value'].")
            float(self.correct_answer["value"])
        return self


class QuestionStaffOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    concept_id: uuid.UUID
    subject_id: Optional[uuid.UUID] = None
    subject_name: Optional[str] = None
    question_type: QuestionType
    difficulty: DifficultyLevel
    prompt: str
    correct_answer: dict[str, Any]
    numeric_tolerance: Optional[float] = None
    explanation: str
    marks: float
    is_active: bool
    options: List[QuestionOptionStaffOut] = Field(default_factory=list)


class QuestionPublicOut(BaseModel):
    """Sanitized question schema for students (never exposes correct_answer or explanation)."""

    id: uuid.UUID
    concept_id: uuid.UUID
    question_type: QuestionType
    difficulty: DifficultyLevel
    prompt: str
    marks: float
    options: List[QuestionOptionPublicOut] = Field(default_factory=list)


class QuestionSeedOut(BaseModel):
    class_id: uuid.UUID
    questions_created: int


class AIQuestionGenerateIn(BaseModel):
    concept_id: uuid.UUID
    subject_id: Optional[uuid.UUID] = None
    subject_name: Optional[str] = None
    question_type: QuestionType = "mcq"
    difficulty: DifficultyLevel = "medium"
    count: int = Field(default=3, ge=1, le=10)
    save_to_bank: bool = True


class AIQuestionGenerateOut(BaseModel):
    questions_generated: int
    questions_saved: int
    model: str
    token_usage: Dict[str, Any] = Field(default_factory=dict)
    items: List[QuestionStaffOut]


# ------------------------------------------------------------------------------
# Practice Arena DTOs
# ------------------------------------------------------------------------------
class PracticeAnswerIn(BaseModel):
    question_id: uuid.UUID
    selected_option_id: Optional[uuid.UUID] = None
    answer_text: Optional[str] = None
    time_taken_seconds: int = Field(default=0, ge=0, le=3600)


class PracticeFeedbackOut(BaseModel):
    attempt_id: uuid.UUID
    question_id: uuid.UUID
    is_correct: Optional[bool]
    marks_awarded: float
    max_marks: float
    correct_answer_display: str
    explanation: str
    concept_accuracy_pct: Optional[float] = None
    concept_mastery_status: str


# ------------------------------------------------------------------------------
# Weekly Test DTOs (Teacher & Student)
# ------------------------------------------------------------------------------
class TestQuestionIn(BaseModel):
    question_id: uuid.UUID
    order_index: int = Field(gt=0)
    marks: float = Field(default=1.0, gt=0)


class TestCreate(BaseModel):
    subject_id: uuid.UUID
    chapter_id: Optional[uuid.UUID] = None
    title: str = Field(min_length=3, max_length=255)
    test_type: TestType = "weekly"
    duration_minutes: int = Field(gt=0, le=300)
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    status: TestStatus = "published"
    questions: List[TestQuestionIn] = Field(min_length=1)


class TestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    teacher_id: uuid.UUID
    subject_id: uuid.UUID
    subject_name: Optional[str] = None
    chapter_id: Optional[uuid.UUID] = None
    title: str
    test_type: TestType
    total_marks: float
    duration_minutes: int
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    status: TestStatus
    question_count: int = 0


class StudentTestSummaryOut(BaseModel):
    id: uuid.UUID
    subject_id: uuid.UUID
    subject_name: str
    chapter_id: Optional[uuid.UUID] = None
    title: str
    test_type: TestType
    total_marks: float
    duration_minutes: int
    latest_attempt_id: Optional[uuid.UUID] = None
    latest_attempt_status: Optional[str] = None
    latest_score: Optional[float] = None
    latest_accuracy_pct: Optional[float] = None


class TestAttemptStartOut(BaseModel):
    attempt_id: uuid.UUID
    test_id: uuid.UUID
    title: str
    duration_minutes: int
    total_marks: float
    started_at: datetime
    remaining_seconds: int
    questions: List[QuestionPublicOut]


class TestAnswerSubmissionIn(BaseModel):
    question_id: uuid.UUID
    selected_option_id: Optional[uuid.UUID] = None
    answer_text: Optional[str] = None
    time_taken_seconds: int = Field(default=0, ge=0, le=3600)


class TestSubmitIn(BaseModel):
    answers: List[TestAnswerSubmissionIn]


class AnswerEvaluationOut(BaseModel):
    question_id: uuid.UUID
    prompt: str
    question_type: QuestionType
    selected_option_id: Optional[uuid.UUID] = None
    answer_text: Optional[str] = None
    is_correct: Optional[bool] = None
    marks_awarded: float
    max_marks: float
    correct_answer_display: str
    explanation: str
    feedback_note: Optional[str] = None


class TestAttemptReviewOut(BaseModel):
    attempt_id: uuid.UUID
    test_id: Optional[uuid.UUID] = None
    title: str
    status: str
    started_at: datetime
    submitted_at: Optional[datetime] = None
    total_score: float
    max_score: float
    accuracy_pct: float
    answers: List[AnswerEvaluationOut]


class TeacherAttemptSummaryOut(BaseModel):
    attempt_id: uuid.UUID
    test_id: uuid.UUID
    student_id: uuid.UUID
    student_name: str
    status: str
    total_score: float
    max_score: float
    accuracy_pct: float
    submitted_at: Optional[datetime] = None
    pending_subjective_count: int = 0


class SubjectiveGradeItemIn(BaseModel):
    question_id: uuid.UUID
    marks_awarded: float = Field(ge=0)
    is_correct: bool
    feedback_note: Optional[str] = None


class SubjectiveEvaluationIn(BaseModel):
    grades: List[SubjectiveGradeItemIn] = Field(min_length=1)
