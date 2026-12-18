import uuid
from datetime import date
from typing import List, Optional

from pydantic import BaseModel


class HealthOut(BaseModel):
    status: str
    environment: str
    service: str


class UpcomingExamSummary(BaseModel):
    id: uuid.UUID
    title: str
    event_date: date
    subject_name: Optional[str] = None


class AdminSubjectSummaryOut(BaseModel):
    subject_id: uuid.UUID
    name: str
    code: str
    class_name: Optional[str] = None
    chapters_count: int = 0
    enrolled_students_count: int = 0


class AdminOverviewOut(BaseModel):
    total_students: int
    total_teachers: int
    active_batches: int
    active_subjects_count: int = 0
    attendance_pct: Optional[float] = None
    overall_performance_pct: Optional[float] = None
    interventions_pending: int
    upcoming_examinations: List[UpcomingExamSummary]
    subject_summaries: List[AdminSubjectSummaryOut] = []


class TeacherOverviewOut(BaseModel):
    teacher_name: str
    assigned_students_count: int
    pending_interventions_count: int
    pending_evaluations_count: int
    upcoming_examinations: List[UpcomingExamSummary]


class StudentOverviewOut(BaseModel):
    student_name: str
    class_name: Optional[str] = None
    assigned_subjects_count: int
    available_chapters_count: int
    weak_concepts_count: int
    pending_revisions_count: int
    upcoming_tests_count: int


class LinkedChildSummary(BaseModel):
    student_id: uuid.UUID
    full_name: str
    class_name: Optional[str] = None
    attendance_pct: Optional[float] = None
    weak_concepts_count: int
    pending_assignments_count: int
    latest_weekly_report_date: Optional[date] = None


class ParentOverviewOut(BaseModel):
    parent_name: str
    children: List[LinkedChildSummary]
    upcoming_examinations: List[UpcomingExamSummary]
