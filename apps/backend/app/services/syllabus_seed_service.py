import uuid
from typing import Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Chapter, Concept, LearningMaterial, SchoolClass, Subject
from app.schemas.academic import SyllabusInitOut
from app.services.cbse_class10_ch1_data import CBSE_CLASS_10_CH1_SYLLABUS as CBSE_CLASS_10_SYLLABUS
from app.services.cbse_class10_curriculum_data import (
    CBSE_CLASS_10_EXPANSION_CHAPTERS,
    SCIENCE_UNIT_METADATA,
    format_unit_label,
)


def _seed_chapter_items(
    db: Session,
    class_id: uuid.UUID,
    items: list,
    uploaded_by: Optional[uuid.UUID] = None,
    refresh_content: bool = False,
) -> tuple[int, int, int]:
    subjects_created = 0
    chapters_created = 0
    concepts_created = 0

    for item in items:
        subject = db.scalar(
            select(Subject).where(
                Subject.class_id == class_id,
                Subject.code == item["subject_code"],
            )
        )
        if subject is None:
            subject = Subject(
                class_id=class_id,
                name=item["subject_name"],
                code=item["subject_code"],
                description=item["description"],
                is_active=True,
            )
            db.add(subject)
            db.flush()
            subjects_created += 1

        chapter = db.scalar(
            select(Chapter).where(
                Chapter.subject_id == subject.id,
                Chapter.chapter_number == item["chapter_number"],
            )
        )
        if chapter is None:
            chapter = Chapter(
                subject_id=subject.id,
                chapter_number=item["chapter_number"],
                title=item["chapter_title"],
                glimpse=item["glimpse"],
                learning_objectives=item["learning_objectives"],
                is_published=True,
                is_active=True,
            )
            db.add(chapter)
            db.flush()
            chapters_created += 1
        elif item["subject_code"] == "SCI-10" and chapter.unit_number is None:
            unit_info = SCIENCE_UNIT_METADATA.get(chapter.chapter_number)
            if unit_info is not None:
                existing_objs = list(chapter.learning_objectives or [])
                chapter.learning_objectives = [format_unit_label(unit_info), *existing_objs]

        for c_data in item["concepts"]:
            existing_concept = db.scalar(
                select(Concept).where(
                    Concept.chapter_id == chapter.id,
                    Concept.order_index == c_data["order_index"],
                )
            )
            if existing_concept is None:
                existing_concept = db.scalar(
                    select(Concept).where(
                        Concept.chapter_id == chapter.id,
                        func.lower(Concept.title) == c_data["title"].lower(),
                    )
                )
            if existing_concept is None:
                db.add(
                    Concept(
                        chapter_id=chapter.id,
                        order_index=c_data["order_index"],
                        title=c_data["title"],
                        simple_explanation=c_data["simple_explanation"],
                        detailed_explanation=c_data["detailed_explanation"],
                        examples=c_data["examples"],
                        formulas_definitions=c_data["formulas_definitions"],
                        quick_revision_notes=c_data["quick_revision_notes"],
                        syllabus_status=c_data["syllabus_status"],
                        is_active=True,
                    )
                )
                concepts_created += 1
            elif refresh_content:
                # Preserve existing Concept.id, order_index, title, and syllabus_status while upgrading educational content in place.
                existing_concept.simple_explanation = c_data["simple_explanation"]
                existing_concept.detailed_explanation = c_data["detailed_explanation"]
                existing_concept.examples = c_data["examples"]
                existing_concept.formulas_definitions = c_data["formulas_definitions"]
                existing_concept.quick_revision_notes = c_data["quick_revision_notes"]

        if uploaded_by is not None:
            default_mat_title = f"{chapter.title} — Core Study & Formula Sheet"
            existing_mat = db.scalar(
                select(LearningMaterial).where(
                    LearningMaterial.chapter_id == chapter.id,
                    LearningMaterial.title == default_mat_title,
                )
            )
            if existing_mat is None:
                db.add(
                    LearningMaterial(
                        chapter_id=chapter.id,
                        uploaded_by=uploaded_by,
                        title=default_mat_title,
                        material_type="note",
                        content_body=(
                            f"Chapter Summary ({item['subject_name']}): {chapter.glimpse}\n"
                            + "\n".join(f"- {obj}" for obj in (chapter.learning_objectives or []))
                        ),
                        is_published=True,
                    )
                )

    return subjects_created, chapters_created, concepts_created


def initialize_cbse_class10_syllabus(
    db: Session,
    class_id: uuid.UUID,
    uploaded_by: Optional[uuid.UUID] = None,
    full_curriculum: bool = False,
    refresh_content: bool = False,
) -> SyllabusInitOut:
    """Idempotently seed CBSE Class 10 Mathematics and Science Chapter 1 (or all 14 chapters when full_curriculum=True)."""
    school_class = db.get(SchoolClass, class_id)
    if school_class is None:
        raise ValueError("Target class not found.")

    items = (
        [*CBSE_CLASS_10_SYLLABUS, *CBSE_CLASS_10_EXPANSION_CHAPTERS]
        if full_curriculum
        else CBSE_CLASS_10_SYLLABUS
    )
    subjects_created, chapters_created, concepts_created = _seed_chapter_items(
        db,
        class_id,
        items,
        uploaded_by=uploaded_by,
        refresh_content=refresh_content,
    )

    db.commit()
    return SyllabusInitOut(
        class_id=class_id,
        subjects_created=subjects_created,
        chapters_created=chapters_created,
        concepts_created=concepts_created,
    )


def expand_cbse_class10_curriculum(
    db: Session,
    class_id: uuid.UUID,
    uploaded_by: Optional[uuid.UUID] = None,
    refresh_content: bool = False,
) -> SyllabusInitOut:
    """Idempotently expand CBSE Class 10 Mathematics & Science to all 14 chapters & subtopics without overwriting Chapter 1 IDs."""
    return initialize_cbse_class10_syllabus(
        db,
        class_id,
        uploaded_by=uploaded_by,
        full_curriculum=True,
        refresh_content=refresh_content,
    )
