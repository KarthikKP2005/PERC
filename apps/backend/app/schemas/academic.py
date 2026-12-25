import uuid
from datetime import date, datetime
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


SyllabusStatus = Literal["active", "enrichment", "archived"]
MaterialType = Literal["pdf", "note", "video_link", "worksheet"]
EducationBoard = Literal["CBSE", "ICSE", "STATE_BOARD", "OTHER"]

_BOARD_LABELS = {
    "CBSE": "CBSE",
    "ICSE": "ICSE",
    "STATE_BOARD": "State Board",
    "OTHER": "Other",
}


def format_board_display(board: str, other_board_name: Optional[str] = None) -> str:
    if board == "OTHER" and other_board_name and other_board_name.strip():
        return other_board_name.strip()
    return _BOARD_LABELS.get(board, board)


# ------------------------------------------------------------------------------
# Classes & Subjects
# ------------------------------------------------------------------------------
class ClassCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    board: str = Field(default="CBSE", min_length=2, max_length=50)
    academic_year: str = Field(min_length=4, max_length=20)
    is_active: bool = True


class ClassUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    board: Optional[str] = Field(default=None, min_length=2, max_length=50)
    academic_year: Optional[str] = Field(default=None, min_length=4, max_length=20)
    is_active: Optional[bool] = None


class ClassOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    board: str
    academic_year: str
    is_active: bool


class SubjectCreate(BaseModel):
    class_id: uuid.UUID
    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=2, max_length=40)
    description: Optional[str] = None
    is_active: bool = True


class SubjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    code: Optional[str] = Field(default=None, min_length=2, max_length=40)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class SubjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    class_id: uuid.UUID
    name: str
    code: str
    description: Optional[str] = None
    is_active: bool


# ------------------------------------------------------------------------------
# Chapters & Concepts
# ------------------------------------------------------------------------------
class ChapterCreate(BaseModel):
    subject_id: uuid.UUID
    chapter_number: int = Field(gt=0)
    title: str = Field(min_length=2, max_length=255)
    glimpse: str = ""
    learning_objectives: List[str] = Field(default_factory=list)
    is_published: bool = False
    is_active: bool = True


class ChapterUpdate(BaseModel):
    chapter_number: Optional[int] = Field(default=None, gt=0)
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    glimpse: Optional[str] = None
    learning_objectives: Optional[List[str]] = None
    is_published: Optional[bool] = None
    is_active: Optional[bool] = None


class ChapterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    subject_id: uuid.UUID
    chapter_number: int
    title: str
    glimpse: str
    learning_objectives: List[Any]
    unit_number: Optional[int] = None
    unit_name: Optional[str] = None
    unit_marks: Optional[int] = None
    is_published: bool
    is_active: bool


class ConceptCreate(BaseModel):
    chapter_id: uuid.UUID
    order_index: int = Field(gt=0)
    title: str = Field(min_length=2, max_length=255)
    simple_explanation: str = ""
    detailed_explanation: str = ""
    examples: List[Any] = Field(default_factory=list)
    formulas_definitions: List[Any] = Field(default_factory=list)
    quick_revision_notes: str = ""
    syllabus_status: SyllabusStatus = "active"
    is_active: bool = True


class ConceptUpdate(BaseModel):
    order_index: Optional[int] = Field(default=None, gt=0)
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    simple_explanation: Optional[str] = None
    detailed_explanation: Optional[str] = None
    examples: Optional[List[Any]] = None
    formulas_definitions: Optional[List[Any]] = None
    quick_revision_notes: Optional[str] = None
    syllabus_status: Optional[SyllabusStatus] = None
    is_active: Optional[bool] = None


class ConceptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    chapter_id: uuid.UUID
    order_index: int
    title: str
    simple_explanation: str
    detailed_explanation: str
    examples: List[Any]
    formulas_definitions: List[Any]
    quick_revision_notes: str
    important_points: List[str] = Field(default_factory=list)
    quick_revision_bullets: List[str] = Field(default_factory=list)
    common_mistakes: List[str] = Field(default_factory=list)
    exam_preparation: List[str] = Field(default_factory=list)
    syllabus_status: SyllabusStatus
    is_active: bool
    is_taught: Optional[bool] = None


# ------------------------------------------------------------------------------
# Learning Materials
# ------------------------------------------------------------------------------
class LearningMaterialCreate(BaseModel):
    chapter_id: uuid.UUID
    concept_id: Optional[uuid.UUID] = None
    title: str = Field(min_length=2, max_length=255)
    material_type: MaterialType
    storage_path: Optional[str] = None
    content_body: Optional[str] = None
    is_published: bool = True


class LearningMaterialUpdate(BaseModel):
    concept_id: Optional[uuid.UUID] = None
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    material_type: Optional[MaterialType] = None
    storage_path: Optional[str] = None
    content_body: Optional[str] = None
    is_published: Optional[bool] = None


class LearningMaterialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    chapter_id: uuid.UUID
    concept_id: Optional[uuid.UUID] = None
    uploaded_by: uuid.UUID
    title: str
    material_type: MaterialType
    storage_path: Optional[str] = None
    content_body: Optional[str] = None
    is_published: bool
    created_at: datetime


# ------------------------------------------------------------------------------
# Students, Teachers & Allocations
# ------------------------------------------------------------------------------
class ParentInfoIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=255)
    phone: str = Field(min_length=10, max_length=30)
    relationship: Literal["mother", "father", "guardian"] = "guardian"
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_phone(self) -> "ParentInfoIn":
        cleaned = self.phone.strip()
        digits = "".join(ch for ch in cleaned if ch.isdigit())
        if len(digits) < 10 or len(digits) > 15:
            raise ValueError("Parent WhatsApp phone number must contain 10 to 15 digits.")
        self.phone = cleaned
        return self


class StudentCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)
    class_id: uuid.UUID
    academic_year: str = Field(min_length=4, max_length=20)
    education_board: EducationBoard = "CBSE"
    other_board_name: Optional[str] = Field(default=None, max_length=120)
    batch_name: Optional[str] = Field(default=None, max_length=100)
    roll_number: Optional[str] = Field(default=None, max_length=50)
    joining_date: Optional[date] = None
    subject_ids: List[uuid.UUID] = Field(default_factory=list)
    parent: Optional[ParentInfoIn] = None
    auth_user_id: Optional[uuid.UUID] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_education_board(self) -> "StudentCreate":
        if self.education_board == "OTHER":
            cleaned = (self.other_board_name or "").strip()
            if len(cleaned) < 2:
                raise ValueError("Custom board name (at least 2 characters) is required when education_board is OTHER.")
            self.other_board_name = cleaned
        else:
            self.other_board_name = None
        return self


class StudentStatusUpdate(BaseModel):
    is_active: Optional[bool] = None
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    parent_phone: Optional[str] = Field(default=None, max_length=30)
    class_id: Optional[uuid.UUID] = None
    batch_name: Optional[str] = None
    education_board: Optional[EducationBoard] = None
    other_board_name: Optional[str] = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def validate_education_board(self) -> "StudentStatusUpdate":
        if self.education_board == "OTHER":
            cleaned = (self.other_board_name or "").strip()
            if len(cleaned) < 2:
                raise ValueError("Custom board name (at least 2 characters) is required when education_board is OTHER.")
            self.other_board_name = cleaned
        elif self.education_board is not None:
            self.other_board_name = None
        if self.parent_phone is not None:
            cleaned_phone = self.parent_phone.strip()
            if cleaned_phone:
                digits = "".join(ch for ch in cleaned_phone if ch.isdigit())
                if len(digits) < 10 or len(digits) > 15:
                    raise ValueError("Parent WhatsApp phone number must contain 10 to 15 digits.")
                self.parent_phone = cleaned_phone
            else:
                self.parent_phone = None
        return self


class StudentOut(BaseModel):
    student_id: uuid.UUID
    user_id: uuid.UUID
    email: str
    full_name: str
    phone: Optional[str] = None
    class_id: Optional[uuid.UUID] = None
    class_name: Optional[str] = None
    academic_year: str
    education_board: EducationBoard = "CBSE"
    other_board_name: Optional[str] = None
    board_display: str = "CBSE"
    batch_name: Optional[str] = None
    roll_number: Optional[str] = None
    joining_date: date
    is_active: bool
    subject_ids: List[uuid.UUID] = Field(default_factory=list)
    parent_names: List[str] = Field(default_factory=list)
    parent_phones: List[str] = Field(default_factory=list)


class TeacherCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)
    employee_code: Optional[str] = Field(default=None, max_length=50)
    subject_expertise: List[str] = Field(default_factory=list)
    qualification: Optional[str] = Field(default=None, max_length=255)
    auth_user_id: Optional[uuid.UUID] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)


class TeacherUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)
    is_active: Optional[bool] = None
    employee_code: Optional[str] = Field(default=None, max_length=50)
    subject_expertise: Optional[List[str]] = None
    qualification: Optional[str] = Field(default=None, max_length=255)
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)


class TeacherOut(BaseModel):
    teacher_id: uuid.UUID
    user_id: uuid.UUID
    email: str
    full_name: str
    phone: Optional[str] = None
    employee_code: Optional[str] = None
    subject_expertise: List[str]
    qualification: Optional[str] = None
    is_active: bool
    assigned_student_count: int = 0


class TeacherStudentAllocationCreate(BaseModel):
    teacher_id: uuid.UUID
    student_id: uuid.UUID
    subject_id: uuid.UUID
    academic_year: str = Field(min_length=4, max_length=20)


class TeacherStudentAllocationOut(BaseModel):
    id: uuid.UUID
    teacher_id: uuid.UUID
    teacher_name: str
    student_id: uuid.UUID
    student_name: str
    subject_id: uuid.UUID
    subject_name: str
    academic_year: str
    is_active: bool


class StudentSubjectMappingCreate(BaseModel):
    student_id: uuid.UUID
    subject_id: uuid.UUID
    academic_year: str = Field(min_length=4, max_length=20)


class StudentSubjectMappingOut(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    student_name: str
    subject_id: uuid.UUID
    subject_name: str
    academic_year: str
    is_active: bool


class TeachingStatusUpdate(BaseModel):
    class_id: uuid.UUID
    is_completed: bool
    notes: Optional[str] = None


class TeachingStatusOut(BaseModel):
    concept_id: uuid.UUID
    class_id: uuid.UUID
    is_completed: bool
    completed_at: Optional[datetime] = None
    notes: Optional[str] = None


class TeacherAssignedStudentOut(BaseModel):
    student_id: uuid.UUID
    full_name: str
    email: str
    class_id: Optional[uuid.UUID] = None
    class_name: Optional[str] = None
    education_board: EducationBoard = "CBSE"
    other_board_name: Optional[str] = None
    board_display: str = "CBSE"
    batch_name: Optional[str] = None
    subject_id: uuid.UUID
    subject_name: str
    parent_name: Optional[str] = None
    parent_phone: Optional[str] = None


class TeacherAcademicBundleOut(BaseModel):
    subjects: List[SubjectOut]
    chapters: List[ChapterOut]
    concepts: List[ConceptOut]
    materials: List[LearningMaterialOut]


class StudentChapterProgressSummaryOut(ChapterOut):
    is_unlocked: bool = True
    is_passed: bool = False
    best_mastery_pct: float = 0.0
    latest_mastery_pct: Optional[float] = None
    total_attempts: int = 0
    passing_threshold_pct: float = 80.0
    latest_attempt_id: Optional[uuid.UUID] = None
    latest_attempt_status: Optional[str] = None
    first_unlocked_at: Optional[datetime] = None
    passed_at: Optional[datetime] = None


class StudentAcademicBundleOut(BaseModel):
    subjects: List[SubjectOut]
    chapters: List[StudentChapterProgressSummaryOut]


class StudentMaterialOut(BaseModel):
    id: uuid.UUID
    chapter_id: uuid.UUID
    concept_id: Optional[uuid.UUID] = None
    title: str
    material_type: MaterialType
    storage_path: Optional[str] = None
    signed_url: Optional[str] = None
    content_body: Optional[str] = None
    created_at: datetime


class StudentChapterDetailOut(BaseModel):
    chapter: ChapterOut
    subject_name: str
    concepts: List[ConceptOut]
    materials: List[StudentMaterialOut]
    mastery: Optional[StudentChapterProgressSummaryOut] = None


class StudentConceptDetailOut(BaseModel):
    concept: ConceptOut
    chapter_id: uuid.UUID
    chapter_number: int
    chapter_title: str
    subject_name: str
    previous_concept_id: Optional[uuid.UUID] = None
    next_concept_id: Optional[uuid.UUID] = None
    materials: List[StudentMaterialOut]


class SyllabusInitOut(BaseModel):
    class_id: uuid.UUID
    subjects_created: int
    chapters_created: int
    concepts_created: int
