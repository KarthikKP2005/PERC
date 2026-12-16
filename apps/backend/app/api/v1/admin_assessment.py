import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models import User
from app.schemas.assessment import QuestionCreate, QuestionSeedOut, QuestionStaffOut
from app.services import assessment_service
from app.services.question_seed_service import seed_cbse_class10_questions

router = APIRouter(prefix="/admin", tags=["Admin Assessments & Question Bank"])
admin_guard = Depends(require_roles("admin"))


@router.get("/questions", response_model=List[QuestionStaffOut])
def list_questions(
    concept_id: Optional[uuid.UUID] = None,
    chapter_id: Optional[uuid.UUID] = None,
    _: User = admin_guard,
    db: Session = Depends(get_db),
):
    return assessment_service.list_questions_admin(db, concept_id=concept_id, chapter_id=chapter_id)


@router.post("/questions", response_model=QuestionStaffOut, status_code=status.HTTP_201_CREATED)
def create_question(payload: QuestionCreate, _: User = admin_guard, db: Session = Depends(get_db)):
    return assessment_service.create_question(db, payload)


@router.post("/syllabus/initialize-cbse-10-questions/{class_id}", response_model=QuestionSeedOut)
def seed_cbse_questions(class_id: uuid.UUID, _: User = admin_guard, db: Session = Depends(get_db)):
    return seed_cbse_class10_questions(db, class_id)
