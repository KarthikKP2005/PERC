import re
import uuid
from datetime import date, datetime, timezone
from typing import Any, Optional, Tuple

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import ARRAY as PG_ARRAY, JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.services.curriculum_content_helpers import parse_revision_sections

JSONType = JSON().with_variant(JSONB(), "postgresql")
TextArrayType = JSON().with_variant(PG_ARRAY(Text()), "postgresql")
UUIDArrayType = JSON().with_variant(PG_ARRAY(PG_UUID(as_uuid=False)), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SchoolClass(Base, TimestampMixin):
    __tablename__ = "classes"
    __table_args__ = (UniqueConstraint("name", "board", "academic_year", name="uq_class_identity"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    board: Mapped[str] = mapped_column(String(50), default="CBSE", nullable=False)
    academic_year: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class StudentProfile(Base, TimestampMixin):
    __tablename__ = "student_profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    class_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("classes.id"), nullable=True)
    academic_year: Mapped[str] = mapped_column(String(20), nullable=False)
    education_board: Mapped[str] = mapped_column(String(32), default="CBSE", nullable=False)
    other_board_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    batch_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    roll_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    joining_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    guardian_consent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship("User")
    school_class: Mapped[Optional["SchoolClass"]] = relationship("SchoolClass")


class TeacherProfile(Base, TimestampMixin):
    __tablename__ = "teacher_profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    employee_code: Mapped[Optional[str]] = mapped_column(String(50), unique=True, nullable=True)
    subject_expertise: Mapped[list[str]] = mapped_column(TextArrayType, default=list, nullable=False)
    qualification: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    user: Mapped["User"] = relationship("User")


class ParentProfile(Base, TimestampMixin):
    __tablename__ = "parent_profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    occupation: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    preferred_channel: Mapped[str] = mapped_column(String(32), default="in_app", nullable=False)
    whatsapp_opt_in: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped["User"] = relationship("User")


class StudentParentMapping(Base, TimestampMixin):
    __tablename__ = "student_parent_mapping"
    __table_args__ = (UniqueConstraint("student_id", "parent_id", name="uq_student_parent"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    parent_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("parent_profiles.id"), nullable=False)
    relationship_type: Mapped[str] = mapped_column("relationship", String(32), default="guardian", nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Subject(Base, TimestampMixin):
    __tablename__ = "subjects"
    __table_args__ = (UniqueConstraint("class_id", "code", name="uq_subject_class_code"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("classes.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class TeacherStudentMapping(Base, TimestampMixin):
    __tablename__ = "teacher_student_mapping"
    __table_args__ = (UniqueConstraint("teacher_id", "student_id", "subject_id", name="uq_teacher_student_subject"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("teacher_profiles.id"), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False)
    academic_year: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class StudentSubjectMapping(Base, TimestampMixin):
    __tablename__ = "student_subject_mapping"
    __table_args__ = (UniqueConstraint("student_id", "subject_id", name="uq_student_subject"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False)
    academic_year: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


_UNIT_ROMAN_MAP = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
    "IX": 9,
    "X": 10,
}
_UNIT_PATTERN = re.compile(
    r"Unit\s+(I|II|III|IV|V|VI|VII|VIII|IX|X|\d+)\s*[—:\-]\s*([^\(\n]+?)\s*\((\d+)\s*marks?\)",
    re.IGNORECASE,
)


def parse_chapter_unit_metadata(
    learning_objectives: Any, glimpse: str
) -> Tuple[Optional[int], Optional[str], Optional[int]]:
    candidates: list[str] = []
    if isinstance(learning_objectives, list):
        candidates.extend(str(item) for item in learning_objectives)
    if glimpse:
        candidates.append(glimpse)
    for text in candidates:
        match = _UNIT_PATTERN.search(text)
        if match:
            raw_num = match.group(1).upper()
            unit_num = _UNIT_ROMAN_MAP.get(raw_num)
            if unit_num is None:
                try:
                    unit_num = int(raw_num)
                except ValueError:
                    unit_num = None
            unit_name = match.group(2).strip()
            unit_marks = int(match.group(3))
            return unit_num, unit_name, unit_marks
    return None, None, None


class Chapter(Base, TimestampMixin):
    __tablename__ = "chapters"
    __table_args__ = (UniqueConstraint("subject_id", "chapter_number", name="uq_chapter_subject_num"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False)
    chapter_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    glimpse: Mapped[str] = mapped_column(Text, default="", nullable=False)
    learning_objectives: Mapped[list[Any]] = mapped_column(JSONType, default=list, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    @property
    def unit_number(self) -> Optional[int]:
        return parse_chapter_unit_metadata(self.learning_objectives, self.glimpse)[0]

    @property
    def unit_name(self) -> Optional[str]:
        return parse_chapter_unit_metadata(self.learning_objectives, self.glimpse)[1]

    @property
    def unit_marks(self) -> Optional[int]:
        return parse_chapter_unit_metadata(self.learning_objectives, self.glimpse)[2]


class Concept(Base, TimestampMixin):
    __tablename__ = "concepts"
    __table_args__ = (UniqueConstraint("chapter_id", "order_index", name="uq_concept_chapter_order"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chapter_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("chapters.id"), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    simple_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    detailed_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    examples: Mapped[list[Any]] = mapped_column(JSONType, default=list, nullable=False)
    formulas_definitions: Mapped[list[Any]] = mapped_column(JSONType, default=list, nullable=False)
    quick_revision_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    syllabus_status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    @property
    def important_points(self) -> list[str]:
        return parse_revision_sections(self.quick_revision_notes)["important_points"]

    @property
    def quick_revision_bullets(self) -> list[str]:
        return parse_revision_sections(self.quick_revision_notes)["quick_revision_bullets"]

    @property
    def common_mistakes(self) -> list[str]:
        return parse_revision_sections(self.quick_revision_notes)["common_mistakes"]

    @property
    def exam_preparation(self) -> list[str]:
        return parse_revision_sections(self.quick_revision_notes)["exam_preparation"]


class ConceptTeachingProgress(Base, TimestampMixin):
    __tablename__ = "concept_teaching_progress"
    __table_args__ = (UniqueConstraint("teacher_id", "class_id", "concept_id", name="uq_teaching_progress"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("teacher_profiles.id"), nullable=False)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("classes.id"), nullable=False)
    concept_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("concepts.id"), nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class LearningMaterial(Base, TimestampMixin):
    __tablename__ = "learning_materials"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chapter_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("chapters.id"), nullable=False)
    concept_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("concepts.id"), nullable=True)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    material_type: Mapped[str] = mapped_column(String(32), nullable=False)
    storage_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content_body: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Question(Base, TimestampMixin):
    __tablename__ = "questions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    concept_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("concepts.id"), nullable=False)
    question_type: Mapped[str] = mapped_column(String(32), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    correct_answer: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    numeric_tolerance: Mapped[Optional[float]] = mapped_column(Numeric(10, 4), default=0.01, nullable=True)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    marks: Mapped[float] = mapped_column(Numeric(6, 2), default=1.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class QuestionOption(Base, TimestampMixin):
    __tablename__ = "question_options"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("questions.id"), nullable=False)
    option_label: Mapped[str] = mapped_column(String(10), nullable=False)
    option_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class Assignment(Base, TimestampMixin):
    __tablename__ = "assignments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("teacher_profiles.id"), nullable=False)
    student_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("classes.id"), nullable=False)
    chapter_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("chapters.id"), nullable=False)
    concept_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("concepts.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="assigned", nullable=False)


class Test(Base, TimestampMixin):
    __tablename__ = "tests"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("teacher_profiles.id"), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False)
    chapter_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("chapters.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    test_type: Mapped[str] = mapped_column(String(32), default="weekly", nullable=False)
    is_chapter_mastery: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    passing_threshold_pct: Mapped[float] = mapped_column(Numeric(5, 2), default=80.0, nullable=False)
    total_marks: Mapped[float] = mapped_column(Numeric(8, 2), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    scheduled_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    scheduled_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)


class TestQuestion(Base, TimestampMixin):
    __tablename__ = "test_questions"
    __table_args__ = (UniqueConstraint("test_id", "question_id", name="uq_test_question"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("tests.id"), nullable=False)
    question_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("questions.id"), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    marks: Mapped[float] = mapped_column(Numeric(6, 2), default=1.0, nullable=False)
    question_role: Mapped[str] = mapped_column(String(24), default="current_chapter", nullable=False)


class TestAttempt(Base, TimestampMixin):
    __tablename__ = "test_attempts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("tests.id"), nullable=True)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    chapter_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("chapters.id"), nullable=True)
    attempt_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    total_score: Mapped[float] = mapped_column(Numeric(8, 2), default=0.0, nullable=False)
    max_score: Mapped[float] = mapped_column(Numeric(8, 2), default=0.0, nullable=False)
    accuracy_pct: Mapped[float] = mapped_column(Numeric(5, 2), default=0.0, nullable=False)
    chapter_mastery_pct: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True)
    chapter_passed: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    revision_score: Mapped[float] = mapped_column(Numeric(8, 2), default=0.0, nullable=False)
    revision_max_score: Mapped[float] = mapped_column(Numeric(8, 2), default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="in_progress", nullable=False)


class TestAttemptQuestion(Base):
    __tablename__ = "test_attempt_questions"
    __table_args__ = (UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question_snap"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("test_attempts.id", ondelete="CASCADE"), nullable=False
    )
    question_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("questions.id"), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    marks: Mapped[float] = mapped_column(Numeric(6, 2), default=1.0, nullable=False)
    question_role: Mapped[str] = mapped_column(String(24), default="current_chapter", nullable=False)
    exposure_recorded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class StudentQuestionExposure(Base, TimestampMixin):
    __tablename__ = "student_question_exposure"
    __table_args__ = (UniqueConstraint("student_id", "question_id", name="uq_student_question_exposure"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    chapter_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True
    )
    concept_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("concepts.id", ondelete="SET NULL"), nullable=True
    )
    exposure_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_exposed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_answered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_is_correct: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    total_correct_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_incorrect_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_exposure_context: Mapped[str] = mapped_column(String(32), default="practice", nullable=False)
    last_attempt_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("test_attempts.id", ondelete="SET NULL"), nullable=True
    )


class StudentChapterMastery(Base, TimestampMixin):
    __tablename__ = "student_chapter_mastery"
    __table_args__ = (UniqueConstraint("student_id", "chapter_id", name="uq_student_chapter_mastery"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    chapter_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False
    )
    best_mastery_pct: Mapped[float] = mapped_column(Numeric(5, 2), default=0.0, nullable=False)
    latest_mastery_pct: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True)
    total_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_unlocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    first_unlocked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    passed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_attempted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    latest_attempt_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("test_attempts.id", ondelete="SET NULL"), nullable=True
    )
    passed_attempt_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("test_attempts.id", ondelete="SET NULL"), nullable=True
    )


class StudentAnswer(Base, TimestampMixin):
    __tablename__ = "student_answers"
    __table_args__ = (UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attempt_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("test_attempts.id"), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    question_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("questions.id"), nullable=False)
    selected_option_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("question_options.id"), nullable=True)
    answer_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_correct: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    marks_awarded: Mapped[float] = mapped_column(Numeric(6, 2), default=0.0, nullable=False)
    time_taken_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reviewed_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("teacher_profiles.id"), nullable=True)
    feedback_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Attendance(Base, TimestampMixin):
    __tablename__ = "attendance"
    __table_args__ = (UniqueConstraint("student_id", "attendance_date", "subject_id", name="uq_attendance_day"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("teacher_profiles.id"), nullable=False)
    subject_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=True)
    attendance_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    remarks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class ConceptPerformance(Base, TimestampMixin):
    __tablename__ = "concept_performance"
    __table_args__ = (UniqueConstraint("student_id", "concept_id", name="uq_concept_perf"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    concept_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("concepts.id"), nullable=False)
    attempted_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    incorrect_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    accuracy_pct: Mapped[float] = mapped_column(Numeric(5, 2), default=0.0, nullable=False)
    avg_time_seconds: Mapped[float] = mapped_column(Numeric(8, 2), default=0.0, nullable=False)
    mastery_status: Mapped[str] = mapped_column(String(32), default="insufficient_data", nullable=False)
    last_attempted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class RevisionSchedule(Base, TimestampMixin):
    __tablename__ = "revision_schedule"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    concept_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("concepts.id"), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    scheduled_for: Mapped[date] = mapped_column(Date, nullable=False)
    priority: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    recommended_question_ids: Mapped[list[Any]] = mapped_column(UUIDArrayType, default=list, nullable=False)


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recipient_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    channel: Mapped[str] = mapped_column(String(32), default="in_app", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class TeacherFeedback(Base, TimestampMixin):
    __tablename__ = "teacher_feedback"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("teacher_profiles.id"), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    concept_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("concepts.id"), nullable=True)
    test_attempt_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("test_attempts.id"), nullable=True)
    category: Mapped[str] = mapped_column(String(32), default="academic", nullable=False)
    feedback_text: Mapped[str] = mapped_column(Text, nullable=False)
    requires_parent_visibility: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class WeeklyReport(Base, TimestampMixin):
    __tablename__ = "weekly_reports"
    __table_args__ = (UniqueConstraint("student_id", "week_start", "week_end", name="uq_weekly_report_window"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    week_end: Mapped[date] = mapped_column(Date, nullable=False)
    summary_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    attendance_pct: Mapped[float] = mapped_column(Numeric(5, 2), default=0.0, nullable=False)
    avg_test_score: Mapped[float] = mapped_column(Numeric(5, 2), default=0.0, nullable=False)
    practice_accuracy_pct: Mapped[float] = mapped_column(Numeric(5, 2), default=0.0, nullable=False)
    whatsapp_sim_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AcademicCalendar(Base, TimestampMixin):
    __tablename__ = "academic_calendar"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("classes.id"), nullable=False)
    subject_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    event_date: Mapped[date] = mapped_column(Date, nullable=False)


class TeacherIntervention(Base, TimestampMixin):
    __tablename__ = "teacher_interventions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("teacher_profiles.id"), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    trigger_reason: Mapped[str] = mapped_column(Text, nullable=False)
    weak_concept_ids: Mapped[list[Any]] = mapped_column(UUIDArrayType, default=list, nullable=False)
    recommended_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending_review", nullable=False)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class TopicDoubt(Base, TimestampMixin):
    __tablename__ = "topic_doubts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False)
    chapter_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("chapters.id"), nullable=False)
    concept_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("concepts.id"), nullable=False)
    doubt_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="open", nullable=False)
    teacher_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    answered_by_teacher_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teacher_profiles.id"), nullable=True
    )
    assigned_teacher_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teacher_profiles.id"), nullable=True
    )
    answered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    student_read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    origin_type: Mapped[str] = mapped_column(String(24), default="direct", nullable=False)
    ai_session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("ai_doubt_sessions.id"), nullable=True
    )
    escalated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    expired_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class TopicDoubtMessage(Base):
    __tablename__ = "topic_doubt_messages"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doubt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("topic_doubts.id", ondelete="CASCADE"), nullable=False
    )
    sender_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    sender_role: Mapped[str] = mapped_column(String(20), nullable=False)
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AIDoubtSession(Base, TimestampMixin):
    __tablename__ = "ai_doubt_sessions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False)
    chapter_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("chapters.id"), nullable=True
    )
    concept_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("concepts.id"), nullable=True
    )


class AIDoubtMessage(Base):
    __tablename__ = "ai_doubt_messages"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("ai_doubt_sessions.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    token_usage: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ok", nullable=False)
    error_category: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
