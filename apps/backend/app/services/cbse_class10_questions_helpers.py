"""Helper builders for progressive CBSE Class 10 question bank seeding (4 levels per concept)."""

from typing import Any, Dict, List, Tuple


def q_mcq(
    subject_code: str,
    chapter_number: int,
    concept_order: int,
    difficulty: str,
    prompt: str,
    options: List[Tuple[str, str, bool]],
    explanation: str,
    marks: float = 1.0,
) -> Dict[str, Any]:
    """Build an MCQ question payload with 1 correct option."""
    return {
        "subject_code": subject_code,
        "chapter_number": chapter_number,
        "concept_order": concept_order,
        "question_type": "mcq",
        "difficulty": difficulty,
        "prompt": prompt,
        "explanation": explanation,
        "marks": marks,
        "options": options,
    }


def q_num(
    subject_code: str,
    chapter_number: int,
    concept_order: int,
    difficulty: str,
    prompt: str,
    value: float,
    explanation: str,
    marks: float = 2.0,
    tolerance: float = 0.01,
) -> Dict[str, Any]:
    """Build a numerical question payload with numeric tolerance."""
    return {
        "subject_code": subject_code,
        "chapter_number": chapter_number,
        "concept_order": concept_order,
        "question_type": "numerical",
        "difficulty": difficulty,
        "prompt": prompt,
        "correct_answer": {"value": value},
        "numeric_tolerance": tolerance,
        "explanation": explanation,
        "marks": marks,
    }


def q_subj(
    subject_code: str,
    chapter_number: int,
    concept_order: int,
    difficulty: str,
    prompt: str,
    rubric: str,
    explanation: str,
    marks: float = 3.0,
) -> Dict[str, Any]:
    """Build a subjective question payload with grading rubric."""
    return {
        "subject_code": subject_code,
        "chapter_number": chapter_number,
        "concept_order": concept_order,
        "question_type": "subjective",
        "difficulty": difficulty,
        "prompt": prompt,
        "correct_answer": {"rubric": rubric},
        "explanation": explanation,
        "marks": marks,
    }
