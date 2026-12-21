"""Complete CBSE Class 10 Mathematics and Science curriculum dataset (Chapters 2-14 + Unit tags)."""

from typing import Any, Dict, List

from app.services.cbse_class10_maths_ch2_to_8 import CBSE_CLASS_10_MATHS_CH2_TO_8
from app.services.cbse_class10_maths_ch9_to_14 import CBSE_CLASS_10_MATHS_CH9_TO_14
from app.services.cbse_class10_science_ch2_to_8 import CBSE_CLASS_10_SCIENCE_CH2_TO_8
from app.services.cbse_class10_science_ch9_to_14 import CBSE_CLASS_10_SCIENCE_CH9_TO_14


SCIENCE_UNIT_METADATA: Dict[int, Dict[str, Any]] = {
    1: {"unit_number": 1, "unit_roman": "I", "unit_name": "Chemical Substances: Nature & Behaviour", "unit_marks": 25},
    2: {"unit_number": 1, "unit_roman": "I", "unit_name": "Chemical Substances: Nature & Behaviour", "unit_marks": 25},
    3: {"unit_number": 1, "unit_roman": "I", "unit_name": "Chemical Substances: Nature & Behaviour", "unit_marks": 25},
    4: {"unit_number": 1, "unit_roman": "I", "unit_name": "Chemical Substances: Nature & Behaviour", "unit_marks": 25},
    5: {"unit_number": 2, "unit_roman": "II", "unit_name": "World of Living", "unit_marks": 25},
    6: {"unit_number": 2, "unit_roman": "II", "unit_name": "World of Living", "unit_marks": 25},
    7: {"unit_number": 2, "unit_roman": "II", "unit_name": "World of Living", "unit_marks": 25},
    8: {"unit_number": 2, "unit_roman": "II", "unit_name": "World of Living", "unit_marks": 25},
    9: {"unit_number": 3, "unit_roman": "III", "unit_name": "Natural Phenomenon", "unit_marks": 12},
    10: {"unit_number": 3, "unit_roman": "III", "unit_name": "Natural Phenomenon", "unit_marks": 12},
    11: {"unit_number": 4, "unit_roman": "IV", "unit_name": "Effects of Current", "unit_marks": 13},
    12: {"unit_number": 4, "unit_roman": "IV", "unit_name": "Effects of Current", "unit_marks": 13},
    13: {"unit_number": 5, "unit_roman": "V", "unit_name": "Natural Resources", "unit_marks": 5},
    14: {"unit_number": 5, "unit_roman": "V", "unit_name": "Natural Resources", "unit_marks": 5},
}


def format_unit_label(unit_info: Dict[str, Any]) -> str:
    return f"Unit {unit_info['unit_roman']} — {unit_info['unit_name']} ({unit_info['unit_marks']} marks)"


CBSE_CLASS_10_EXPANSION_CHAPTERS: List[Dict[str, Any]] = [
    *CBSE_CLASS_10_MATHS_CH2_TO_8,
    *CBSE_CLASS_10_MATHS_CH9_TO_14,
    *CBSE_CLASS_10_SCIENCE_CH2_TO_8,
    *CBSE_CLASS_10_SCIENCE_CH9_TO_14,
]
