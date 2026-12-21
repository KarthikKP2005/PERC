"""Shared helpers for building and parsing structured CBSE Class 10 concept content."""

from typing import Any, Dict, List


def format_revision_sections(
    important_points: List[str],
    quick_revision_bullets: List[str],
    common_mistakes: List[str],
    exam_preparation: List[str],
) -> str:
    sections: List[str] = []
    if important_points:
        sections.append("Important Points:\n" + "\n".join(f"• {p}" for p in important_points))
    if quick_revision_bullets:
        sections.append("Quick Revision Notes:\n" + "\n".join(f"• {p}" for p in quick_revision_bullets))
    if common_mistakes:
        sections.append("Common Mistakes:\n" + "\n".join(f"• {p}" for p in common_mistakes))
    if exam_preparation:
        sections.append("CBSE Exam Preparation:\n" + "\n".join(f"• {p}" for p in exam_preparation))
    return "\n\n".join(sections)


def parse_revision_sections(raw_text: str) -> Dict[str, List[str]]:
    result: Dict[str, List[str]] = {
        "important_points": [],
        "quick_revision_bullets": [],
        "common_mistakes": [],
        "exam_preparation": [],
    }
    if not raw_text or not raw_text.strip():
        return result

    header_map = {
        "important points:": "important_points",
        "quick revision notes:": "quick_revision_bullets",
        "common mistakes:": "common_mistakes",
        "cbse exam preparation:": "exam_preparation",
        "exam preparation:": "exam_preparation",
    }
    current_key = "quick_revision_bullets"
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        lower = line.lower()
        if lower in header_map:
            current_key = header_map[lower]
            continue
        cleaned = line.lstrip("•-* ").strip()
        if cleaned:
            result[current_key].append(cleaned)
    return result


def build_example(
    title: str,
    problem: str,
    steps: List[str],
    solution: str,
    concept_tag: str,
) -> Dict[str, Any]:
    return {
        "title": title,
        "problem": problem,
        "steps": steps,
        "solution": solution,
        "concept_tag": concept_tag,
    }


def build_formula(
    kind: str,
    label: str,
    expression: str,
    notes: str,
) -> Dict[str, str]:
    return {
        "kind": kind,
        "label": label,
        "expression": expression,
        "notes": notes,
    }


def build_concept(
    order_index: int,
    title: str,
    simple_explanation: str,
    detailed_explanation: str,
    examples: List[Dict[str, Any]],
    formulas_definitions: List[Dict[str, str]],
    important_points: List[str],
    quick_revision_bullets: List[str],
    common_mistakes: List[str],
    exam_preparation: List[str],
    syllabus_status: str = "active",
) -> Dict[str, Any]:
    return {
        "order_index": order_index,
        "title": title,
        "syllabus_status": syllabus_status,
        "simple_explanation": simple_explanation,
        "detailed_explanation": detailed_explanation,
        "examples": examples,
        "formulas_definitions": formulas_definitions,
        "quick_revision_notes": format_revision_sections(
            important_points=important_points,
            quick_revision_bullets=quick_revision_bullets,
            common_mistakes=common_mistakes,
            exam_preparation=exam_preparation,
        ),
    }
