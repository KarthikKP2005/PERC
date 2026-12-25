import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models import User
from app.schemas.academic import (
    ChapterCreate,
    ChapterOut,
    ChapterUpdate,
    ClassCreate,
    ClassOut,
    ClassUpdate,
    ConceptCreate,
    ConceptOut,
    ConceptUpdate,
    LearningMaterialCreate,
    LearningMaterialOut,
    LearningMaterialUpdate,
    StudentCreate,
    StudentOut,
    StudentStatusUpdate,
    StudentSubjectMappingCreate,
    StudentSubjectMappingOut,
    SubjectCreate,
    SubjectOut,
    SubjectUpdate,
    SyllabusInitOut,
    TeacherCreate,
    TeacherOut,
    TeacherStudentAllocationCreate,
    TeacherStudentAllocationOut,
    TeacherUpdate,
)
from app.services import academic_service
from app.services.syllabus_seed_service import (
    expand_cbse_class10_curriculum,
    initialize_cbse_class10_syllabus,
)

router = APIRouter(prefix="/admin", tags=["Admin Academic Management"])
admin_guard = Depends(require_roles("admin"))


@router.get("/classes", response_model=List[ClassOut])
def list_classes(_: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.list_classes(db)


@router.post("/classes", response_model=ClassOut, status_code=status.HTTP_201_CREATED)
def create_class(payload: ClassCreate, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.create_class(db, payload)


@router.patch("/classes/{class_id}", response_model=ClassOut)
def update_class(class_id: uuid.UUID, payload: ClassUpdate, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.update_class(db, class_id, payload)


@router.get("/subjects", response_model=List[SubjectOut])
def list_subjects(
    class_id: Optional[uuid.UUID] = None,
    include_archived: bool = False,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return academic_service.list_subjects(db, class_id, include_archived=include_archived)


@router.post("/subjects", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
def create_subject(payload: SubjectCreate, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.create_subject(db, payload)


@router.patch("/subjects/{subject_id}", response_model=SubjectOut)
def update_subject(subject_id: uuid.UUID, payload: SubjectUpdate, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.update_subject(db, subject_id, payload)


@router.post("/subjects/{subject_id}/archive", response_model=SubjectOut)
def archive_subject(subject_id: uuid.UUID, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.set_subject_active(db, subject_id, is_active=False)


@router.post("/subjects/{subject_id}/restore", response_model=SubjectOut)
def restore_subject(subject_id: uuid.UUID, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.set_subject_active(db, subject_id, is_active=True)


@router.get("/chapters", response_model=List[ChapterOut])
def list_chapters(subject_id: Optional[uuid.UUID] = None, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.list_chapters(db, subject_id)


@router.post("/chapters", response_model=ChapterOut, status_code=status.HTTP_201_CREATED)
def create_chapter(payload: ChapterCreate, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.create_chapter(db, payload)


@router.patch("/chapters/{chapter_id}", response_model=ChapterOut)
def update_chapter(chapter_id: uuid.UUID, payload: ChapterUpdate, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.update_chapter(db, chapter_id, payload)


@router.get("/concepts", response_model=List[ConceptOut])
def list_concepts(chapter_id: Optional[uuid.UUID] = None, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.list_concepts(db, chapter_id)


@router.post("/concepts", response_model=ConceptOut, status_code=status.HTTP_201_CREATED)
def create_concept(payload: ConceptCreate, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.create_concept(db, payload)


@router.patch("/concepts/{concept_id}", response_model=ConceptOut)
def update_concept(concept_id: uuid.UUID, payload: ConceptUpdate, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.update_concept(db, concept_id, payload)


@router.post("/syllabus/initialize-cbse-10/{class_id}", response_model=SyllabusInitOut)
def seed_cbse_class10(
    class_id: uuid.UUID,
    full: bool = False,
    current_user: User = admin_guard,
    db: Session = Depends(get_db),
):
    try:
        return initialize_cbse_class10_syllabus(
            db,
            class_id,
            uploaded_by=current_user.id,
            full_curriculum=full,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/syllabus/expand-cbse-10/{class_id}", response_model=SyllabusInitOut)
def expand_cbse_class10(
    class_id: uuid.UUID,
    refresh_content: bool = False,
    current_user: User = admin_guard,
    db: Session = Depends(get_db),
):
    try:
        return expand_cbse_class10_curriculum(
            db,
            class_id,
            uploaded_by=current_user.id,
            refresh_content=refresh_content,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/materials", response_model=List[LearningMaterialOut])
def list_materials(chapter_id: Optional[uuid.UUID] = None, _: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.list_materials_admin(db, chapter_id)


@router.post("/materials", response_model=LearningMaterialOut, status_code=status.HTTP_201_CREATED)
def create_material(
    payload: LearningMaterialCreate,
    current_user: User = admin_guard,
    db: Session = Depends(get_db),
):
    return academic_service.create_material_admin(db, current_user, payload)


@router.patch("/materials/{material_id}", response_model=LearningMaterialOut)
def update_material(
    material_id: uuid.UUID,
    payload: LearningMaterialUpdate,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return academic_service.update_material_admin(db, material_id, payload)


@router.get("/students", response_model=List[StudentOut])
def list_students(_: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.list_students(db)


@router.post("/students", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def create_student(
    payload: StudentCreate,
    _: User = admin_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return academic_service.create_student(db, payload, settings=settings)


@router.patch("/students/{student_id}", response_model=StudentOut)
def update_student(
    student_id: uuid.UUID,
    payload: StudentStatusUpdate,
    _: User = admin_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return academic_service.update_student_status(db, student_id, payload, settings=settings)


@router.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(
    student_id: uuid.UUID,
    _: User = admin_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    academic_service.delete_student(db, student_id, settings=settings)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/teachers", response_model=List[TeacherOut])
def list_teachers(_: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.list_teachers(db)


@router.post("/teachers", response_model=TeacherOut, status_code=status.HTTP_201_CREATED)
def create_teacher(
    payload: TeacherCreate,
    _: User = admin_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return academic_service.create_teacher(db, payload, settings=settings)


@router.patch("/teachers/{teacher_id}", response_model=TeacherOut)
def update_teacher(
    teacher_id: uuid.UUID,
    payload: TeacherUpdate,
    _: User = admin_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    return academic_service.update_teacher(db, teacher_id, payload, settings=settings)


@router.delete("/teachers/{teacher_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_teacher(
    teacher_id: uuid.UUID,
    admin_user: User = admin_guard,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    academic_service.delete_teacher(db, teacher_id, admin_user.id, settings=settings)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/allocations/teacher-student", response_model=List[TeacherStudentAllocationOut])
def list_teacher_student_allocations(_: User = admin_guard, db: Session = Depends(get_db)):
    return academic_service.list_teacher_student_allocations(db)


@router.post(
    "/allocations/teacher-student",
    response_model=TeacherStudentAllocationOut,
    status_code=status.HTTP_201_CREATED,
)
def create_teacher_student_allocation(
    payload: TeacherStudentAllocationCreate,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return academic_service.allocate_teacher_student(db, payload)


@router.delete("/allocations/teacher-student/{allocation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_teacher_student_allocation(allocation_id: uuid.UUID, _: User = admin_guard, db: Session = Depends(get_db)):
    academic_service.deactivate_teacher_student_allocation(db, allocation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/allocations/student-subject", response_model=List[StudentSubjectMappingOut])
def list_student_subject_mappings(
    student_id: Optional[uuid.UUID] = None,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return academic_service.list_student_subject_mappings(db, student_id)


@router.post(
    "/allocations/student-subject",
    response_model=StudentSubjectMappingOut,
    status_code=status.HTTP_201_CREATED,
)
def create_student_subject_mapping(
    payload: StudentSubjectMappingCreate,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return academic_service.map_student_subject(db, payload)


@router.delete("/allocations/student-subject/{mapping_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student_subject_mapping(mapping_id: uuid.UUID, _: User = admin_guard, db: Session = Depends(get_db)):
    academic_service.deactivate_student_subject_mapping(db, mapping_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
