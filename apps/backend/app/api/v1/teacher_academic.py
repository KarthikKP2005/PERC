from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models import User
from app.schemas.academic import (
    LearningMaterialCreate,
    LearningMaterialOut,
    LearningMaterialUpdate,
    TeacherAcademicBundleOut,
    TeacherAssignedStudentOut,
    TeachingStatusOut,
    TeachingStatusUpdate,
)
from app.services import academic_service
from app.services.storage_service import upload_material_bytes

router = APIRouter(prefix="/teacher", tags=["Teacher Academic Responsibilities"])
teacher_guard = Depends(require_roles("teacher"))


@router.get("/students", response_model=List[TeacherAssignedStudentOut])
def list_assigned_students(current_user: User = teacher_guard, db: Session = Depends(get_db)):
    return academic_service.get_teacher_assigned_students(db, current_user)


@router.get("/academic", response_model=TeacherAcademicBundleOut)
def read_assigned_academic_content(current_user: User = teacher_guard, db: Session = Depends(get_db)):
    return academic_service.get_teacher_academic_bundle(db, current_user)


@router.post("/concepts/{concept_id}/teaching-status", response_model=TeachingStatusOut)
def update_concept_teaching_status(
    concept_id: uuid.UUID,
    payload: TeachingStatusUpdate,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return academic_service.set_teacher_concept_status(db, current_user, concept_id, payload)


@router.post("/materials", response_model=LearningMaterialOut, status_code=status.HTTP_201_CREATED)
def upload_teacher_material(
    payload: LearningMaterialCreate,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return academic_service.create_material_teacher(db, current_user, payload)


@router.post("/materials/upload", response_model=LearningMaterialOut, status_code=status.HTTP_201_CREATED)
async def upload_teacher_material_file(
    chapter_id: uuid.UUID = Form(...),
    title: str = Form(...),
    concept_id: Optional[uuid.UUID] = Form(default=None),
    material_type: str = Form(default="pdf"),
    file: UploadFile = File(...),
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    academic_service.verify_teacher_can_access_chapter(db, current_user, chapter_id)
    raw_bytes = await file.read()
    storage_path = upload_material_bytes(
        chapter_id=chapter_id,
        filename=file.filename or "material.pdf",
        content_type=file.content_type or "application/pdf",
        data=raw_bytes,
        settings=settings,
    )
    return academic_service.create_material_teacher(
        db,
        current_user,
        LearningMaterialCreate(
            chapter_id=chapter_id,
            concept_id=concept_id,
            title=title.strip(),
            material_type=material_type,  # type: ignore[arg-type]
            storage_path=storage_path,
            is_published=True,
        ),
    )


@router.patch("/materials/{material_id}", response_model=LearningMaterialOut)
def update_teacher_material(
    material_id: uuid.UUID,
    payload: LearningMaterialUpdate,
    current_user: User = teacher_guard,
    db: Session = Depends(get_db),
):
    return academic_service.update_material_teacher(db, current_user, material_id, payload)
