from typing import List
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models import User
from app.schemas.academic import (
    StudentAcademicBundleOut,
    StudentChapterDetailOut,
    StudentChapterProgressSummaryOut,
    StudentConceptDetailOut,
    StudentMaterialOut,
)
from app.services import academic_service

router = APIRouter(prefix="/student", tags=["Student Academic"])
student_guard = Depends(require_roles("student"))


@router.get("/academic", response_model=StudentAcademicBundleOut)
def read_student_academic(
    current_user: User = student_guard,
    db: Session = Depends(get_db),
):
    return academic_service.get_student_academic_bundle(db, current_user)


@router.get("/chapters/mastery", response_model=List[StudentChapterProgressSummaryOut])
def read_student_chapter_mastery(
    current_user: User = student_guard,
    db: Session = Depends(get_db),
):
    return academic_service.get_student_chapter_mastery_list(db, current_user)


@router.get("/chapters/{chapter_id}", response_model=StudentChapterDetailOut)
def read_student_chapter_detail(
    chapter_id: uuid.UUID,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return academic_service.get_student_chapter_detail(db, current_user, chapter_id, settings)


@router.get("/concepts/{concept_id}", response_model=StudentConceptDetailOut)
def read_student_concept_detail(
    concept_id: uuid.UUID,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return academic_service.get_student_concept_detail(db, current_user, concept_id, settings)


@router.get("/materials/{material_id}/access", response_model=StudentMaterialOut)
def read_student_material_access(
    material_id: uuid.UUID,
    current_user: User = student_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return academic_service.get_student_material_access(db, current_user, material_id, settings)
