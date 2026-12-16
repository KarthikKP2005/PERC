import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


AttendanceStatus = Literal["present", "absent", "late", "excused"]
FeedbackCategory = Literal["academic", "attendance", "intervention", "praise"]
InterventionAction = Literal["approve", "resolve", "dismiss"]
CalendarEventType = Literal["exam", "holiday", "milestone"]


# ------------------------------------------------------------------------------
# Teacher Attempt Grading Detail
# ------------------------------------------------------------------------------
class TeacherAttemptAnswerItemOut(BaseModel):
    question_id: uuid.UUID
    prompt: str
    question_type: str
    max_marks: float
    selected_option_id: Optional[uuid.UUID] = None
    answer_text: Optional[str] = None
    is_correct: Optional[bool] = None
    marks_awarded: float
    feedback_note: Optional[str] = None


class TeacherAttemptDetailOut(BaseModel):
    attempt_id: uuid.UUID
    test_id: uuid.UUID
    test_title: str
    student_id: uuid.UUID
    student_name: str
    status: str
    total_score: float
    max_score: float
    accuracy_pct: float
    submitted_at: Optional[datetime] = None
    answers: List[TeacherAttemptAnswerItemOut]


# ------------------------------------------------------------------------------
# Attendance
# ------------------------------------------------------------------------------
class AttendanceRecordIn(BaseModel):
    student_id: uuid.UUID
    status: AttendanceStatus
    remarks: Optional[str] = None


class AttendanceBatchIn(BaseModel):
    attendance_date: date
    subject_id: Optional[uuid.UUID] = None
    records: List[AttendanceRecordIn] = Field(min_length=1)


class AttendanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    student_id: uuid.UUID
    teacher_id: uuid.UUID
    subject_id: Optional[uuid.UUID] = None
    attendance_date: date
    status: AttendanceStatus
    remarks: Optional[str] = None


# ------------------------------------------------------------------------------
# Teacher Feedback & Auditable Interventions
# ------------------------------------------------------------------------------
class TeacherFeedbackIn(BaseModel):
    student_id: uuid.UUID
    concept_id: Optional[uuid.UUID] = None
    test_attempt_id: Optional[uuid.UUID] = None
    category: FeedbackCategory = "academic"
    feedback_text: str = Field(min_length=3, max_length=2000)
    requires_parent_visibility: bool = True


class TeacherFeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    teacher_id: uuid.UUID
    teacher_name: Optional[str] = None
    student_id: uuid.UUID
    concept_id: Optional[uuid.UUID] = None
    category: FeedbackCategory
    feedback_text: str
    requires_parent_visibility: bool
    created_at: datetime


class InterventionOut(BaseModel):
    id: uuid.UUID
    teacher_id: uuid.UUID
    student_id: uuid.UUID
    student_name: str
    trigger_reason: str
    weak_concept_ids: List[str]
    recommended_action: Optional[str] = None
    status: str
    approved_at: Optional[datetime] = None
    created_at: datetime


class InterventionReviewIn(BaseModel):
    action: InterventionAction
    recommended_action: Optional[str] = None
    notify_parent: bool = True


# ------------------------------------------------------------------------------
# Academic Calendar, Weekly Reports & Notifications
# ------------------------------------------------------------------------------
class CalendarEventIn(BaseModel):
    class_id: uuid.UUID
    subject_id: Optional[uuid.UUID] = None
    event_type: CalendarEventType = "exam"
    title: str = Field(min_length=2, max_length=255)
    description: Optional[str] = None
    event_date: date


class CalendarEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    class_id: uuid.UUID
    subject_id: Optional[uuid.UUID] = None
    event_type: CalendarEventType
    title: str
    description: Optional[str] = None
    event_date: date


class WeeklyReportOut(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    student_name: Optional[str] = None
    week_start: date
    week_end: date
    attendance_pct: float
    avg_test_score: float
    practice_accuracy_pct: float
    whatsapp_sim_status: str
    summary_json: Dict[str, Any]
    generated_at: datetime


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    type: str
    title: str
    body: str
    channel: str
    payload: Dict[str, Any]
    is_read: bool
    sent_at: Optional[datetime] = None
    created_at: datetime


class ParentAttendanceSummaryOut(BaseModel):
    student_id: uuid.UUID
    student_name: str
    total_days: int
    present_days: int
    absent_days: int
    late_days: int
    attendance_pct: Optional[float] = None
    records: List[AttendanceOut]


class ParentChildDetailOut(BaseModel):
    student_id: uuid.UUID
    student_name: str
    class_name: Optional[str] = None
    attendance_pct: Optional[float] = None
    completed_chapters_count: int
    total_chapters_count: int
    strong_concepts: List[str]
    weak_concepts: List[str]
    test_history: List[Dict[str, Any]]
    pending_assignments: List[Dict[str, Any]]
    teacher_feedback: List[TeacherFeedbackOut]
    upcoming_examinations: List[CalendarEventOut]
