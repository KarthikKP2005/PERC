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


class AdminOverviewOut(BaseModel):
    total_students: int
    total_teachers: int
    active_batches: int
    attendance_pct: Optional[float] = None
    overall_performance_pct: Optional[float] = None
    interventions_pending: int
    upcoming_examinations: List[UpcomingExamSummary]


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
