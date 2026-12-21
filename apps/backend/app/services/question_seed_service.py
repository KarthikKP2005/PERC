import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Chapter, Concept, Question, QuestionOption, Subject
from app.schemas.assessment import QuestionSeedOut
from app.services.cbse_class10_questions_maths_1 import CBSE_CLASS_10_MATHS_QUESTIONS_PART1
from app.services.cbse_class10_questions_maths_2 import CBSE_CLASS_10_MATHS_QUESTIONS_PART2
from app.services.cbse_class10_questions_science_1 import CBSE_CLASS_10_SCIENCE_QUESTIONS_PART1
from app.services.cbse_class10_questions_science_2 import CBSE_CLASS_10_SCIENCE_QUESTIONS_PART2

# Keyed by (subject_code, chapter_number, concept_order_index)
CBSE_CLASS_10_BASE_QUESTIONS = [
    # --- Mathematics: Real Numbers ---
    # 1. Fundamental Theorem of Arithmetic
    {
        "subject_code": "MATH-10",
        "chapter_number": 1,
        "concept_order": 1,
        "question_type": "mcq",
        "difficulty": "easy",
        "prompt": "What is the prime factorization of 140?",
        "explanation": "140 = 2 x 70 = 2 x 2 x 35 = 2^2 x 5 x 7.",
        "marks": 1.0,
        "options": [
            ("A", "2^2 x 5 x 7", True),
            ("B", "2 x 5^2 x 7", False),
            ("C", "2^2 x 3 x 7", False),
            ("D", "2 x 3 x 5 x 7", False),
        ],
    },
    {
        "subject_code": "MATH-10",
        "chapter_number": 1,
        "concept_order": 1,
        "question_type": "numerical",
        "difficulty": "medium",
        "prompt": "If 156 = 2^x * 3 * 13, find the value of x.",
        "correct_answer": {"value": 2},
        "numeric_tolerance": 0.0,
        "explanation": "156 = 4 x 39 = 2^2 x 3 x 13, so the exponent x = 2.",
        "marks": 2.0,
    },
    {
        "subject_code": "MATH-10",
        "chapter_number": 1,
        "concept_order": 1,
        "question_type": "mcq",
        "difficulty": "hard",
        "prompt": "For which prime factor pair must a natural number n be divisible so that n ends with the digit 0?",
        "explanation": "Ending with 0 requires divisibility by 10 = 2 x 5, so both 2 and 5 must be prime factors.",
        "marks": 1.0,
        "options": [
            ("A", "2 and 3", False),
            ("B", "2 and 5", True),
            ("C", "3 and 5", False),
            ("D", "5 and 7", False),
        ],
    },
    # 2. HCF and LCM
    {
        "subject_code": "MATH-10",
        "chapter_number": 1,
        "concept_order": 2,
        "question_type": "numerical",
        "difficulty": "easy",
        "prompt": "Find the HCF of 26 and 91 using prime factorization.",
        "correct_answer": {"value": 13},
        "numeric_tolerance": 0.0,
        "explanation": "26 = 2 x 13 and 91 = 7 x 13. The common prime factor is 13.",
        "marks": 1.0,
    },
    {
        "subject_code": "MATH-10",
        "chapter_number": 1,
        "concept_order": 2,
        "question_type": "numerical",
        "difficulty": "medium",
        "prompt": "Given that HCF(306, 657) = 9, find LCM(306, 657).",
        "correct_answer": {"value": 22338},
        "numeric_tolerance": 0.0,
        "explanation": "LCM = (306 x 657) / 9 = 34 x 657 = 22338.",
        "marks": 2.0,
    },
    {
        "subject_code": "MATH-10",
        "chapter_number": 1,
        "concept_order": 2,
        "question_type": "mcq",
        "difficulty": "hard",
        "prompt": "If p = a*b^2 and q = a^3*b where a and b are prime numbers, what is LCM(p, q)?",
        "explanation": "LCM takes the highest power of each prime: a^3 * b^2.",
        "marks": 1.0,
        "options": [
            ("A", "a * b", False),
            ("B", "a^2 * b^2", False),
            ("C", "a^3 * b^2", True),
            ("D", "a^3 * b^3", False),
        ],
    },
    # 3. Irrational Numbers
    {
        "subject_code": "MATH-10",
        "chapter_number": 1,
        "concept_order": 3,
        "question_type": "mcq",
        "difficulty": "easy",
        "prompt": "Which of the following numbers is irrational?",
        "explanation": "sqrt(4) = 2 and sqrt(9) = 3 are rational, whereas sqrt(5) cannot be expressed as p/q.",
        "marks": 1.0,
        "options": [
            ("A", "sqrt(4)", False),
            ("B", "3 / 7", False),
            ("C", "sqrt(5)", True),
            ("D", "sqrt(9)", False),
        ],
    },
    {
        "subject_code": "MATH-10",
        "chapter_number": 1,
        "concept_order": 3,
        "question_type": "mcq",
        "difficulty": "medium",
        "prompt": "In proving sqrt(2) is irrational, if 2 divides a^2 (for positive integer a), what must be true?",
        "explanation": "By the prime divisibility theorem, if prime p divides a^2, then p divides a.",
        "marks": 1.0,
        "options": [
            ("A", "2 divides a", True),
            ("B", "a must be odd", False),
            ("C", "a equals 2", False),
            ("D", "2 cannot divide a", False),
        ],
    },
    {
        "subject_code": "MATH-10",
        "chapter_number": 1,
        "concept_order": 3,
        "question_type": "subjective",
        "difficulty": "hard",
        "prompt": "Prove that 3 + 2*sqrt(5) is irrational, given that sqrt(5) is irrational.",
        "correct_answer": {"rubric": "Assume rational a/b, isolate sqrt(5) = (a - 3b)/(2b), state contradiction."},
        "explanation": "Isolating sqrt(5) equals a rational fraction (a - 3b)/(2b), contradicting that sqrt(5) is irrational.",
        "marks": 3.0,
    },
    # --- Science: Chemical Reactions and Equations ---
    # 1. Chemical Equations
    {
        "subject_code": "SCI-10",
        "chapter_number": 1,
        "concept_order": 1,
        "question_type": "mcq",
        "difficulty": "easy",
        "prompt": "Why is a magnesium ribbon rubbed with sandpaper before burning in air?",
        "explanation": "Sandpaper removes the protective basic magnesium oxide/carbonate layer so Mg burns cleanly.",
        "marks": 1.0,
        "options": [
            ("A", "To polish it for brightness", False),
            ("B", "To remove the protective magnesium oxide layer", True),
            ("C", "To make it dissolve in water", False),
            ("D", "To cool down the ribbon", False),
        ],
    },
    {
        "subject_code": "SCI-10",
        "chapter_number": 1,
        "concept_order": 1,
        "question_type": "mcq",
        "difficulty": "medium",
        "prompt": "Which physical state symbol denotes a substance dissolved in water?",
        "explanation": "(aq) stands for aqueous solution, meaning dissolved in water.",
        "marks": 1.0,
        "options": [
            ("A", "(s)", False),
            ("B", "(l)", False),
            ("C", "(g)", False),
            ("D", "(aq)", True),
        ],
    },
    # 2. Balancing Chemical Equations
    {
        "subject_code": "SCI-10",
        "chapter_number": 1,
        "concept_order": 2,
        "question_type": "numerical",
        "difficulty": "easy",
        "prompt": "In the balanced equation x*H2 + O2 -> 2*H2O, what is the value of coefficient x?",
        "correct_answer": {"value": 2},
        "numeric_tolerance": 0.0,
        "explanation": "4 H atoms on RHS require 2 H2 molecules on LHS, so x = 2.",
        "marks": 1.0,
    },
    {
        "subject_code": "SCI-10",
        "chapter_number": 1,
        "concept_order": 2,
        "question_type": "numerical",
        "difficulty": "medium",
        "prompt": "In the balanced equation 3Fe + y*H2O -> Fe3O4 + 4H2, what is the stoichiometric coefficient y?",
        "correct_answer": {"value": 4},
        "numeric_tolerance": 0.0,
        "explanation": "Fe3O4 contains 4 oxygen atoms, requiring 4 H2O molecules on the LHS (y = 4).",
        "marks": 2.0,
    },
    {
        "subject_code": "SCI-10",
        "chapter_number": 1,
        "concept_order": 2,
        "question_type": "mcq",
        "difficulty": "hard",
        "prompt": "Balancing a chemical equation directly satisfies which fundamental law?",
        "explanation": "Mass can neither be created nor destroyed; atom counts remain equal on both sides.",
        "marks": 1.0,
        "options": [
            ("A", "Law of Constant Proportions", False),
            ("B", "Law of Conservation of Mass", True),
            ("C", "Avogadro's Law", False),
            ("D", "Boyle's Law", False),
        ],
    },
    # 3. Types of Chemical Reactions
    {
        "subject_code": "SCI-10",
        "chapter_number": 1,
        "concept_order": 3,
        "question_type": "mcq",
        "difficulty": "easy",
        "prompt": "Fe(s) + CuSO4(aq) -> FeSO4(aq) + Cu(s) is an example of which type of reaction?",
        "explanation": "More reactive iron displaces copper from copper sulphate solution.",
        "marks": 1.0,
        "options": [
            ("A", "Combination reaction", False),
            ("B", "Decomposition reaction", False),
            ("C", "Displacement reaction", True),
            ("D", "Double displacement reaction", False),
        ],
    },
    {
        "subject_code": "SCI-10",
        "chapter_number": 1,
        "concept_order": 3,
        "question_type": "mcq",
        "difficulty": "medium",
        "prompt": "Why is respiration considered an exothermic reaction?",
        "explanation": "Glucose combines with oxygen in cells to release energy needed by the body.",
        "marks": 1.0,
        "options": [
            ("A", "It absorbs heat from the lungs", False),
            ("B", "It releases energy during glucose breakdown", True),
            ("C", "It forms a white precipitate", False),
            ("D", "It requires sunlight", False),
        ],
    },
    # 4. Oxidation and Reduction
    {
        "subject_code": "SCI-10",
        "chapter_number": 1,
        "concept_order": 4,
        "question_type": "mcq",
        "difficulty": "easy",
        "prompt": "Which gas is flushed into bags of potato chips to prevent rancidity?",
        "explanation": "Unreactive nitrogen gas displaces oxygen and prevents fat/oil oxidation.",
        "marks": 1.0,
        "options": [
            ("A", "Oxygen", False),
            ("B", "Hydrogen", False),
            ("C", "Nitrogen", True),
            ("D", "Chlorine", False),
        ],
    },
    {
        "subject_code": "SCI-10",
        "chapter_number": 1,
        "concept_order": 4,
        "question_type": "mcq",
        "difficulty": "medium",
        "prompt": "In CuO + H2 -> Cu + H2O, which substance acts as the oxidizing agent?",
        "explanation": "CuO loses oxygen (is reduced) and supplies oxygen to H2, making CuO the oxidizing agent.",
        "marks": 1.0,
        "options": [
            ("A", "CuO", True),
            ("B", "H2", False),
            ("C", "Cu", False),
            ("D", "H2O", False),
        ],
    },
]

CBSE_CLASS_10_QUESTIONS = [
    *CBSE_CLASS_10_BASE_QUESTIONS,
    *CBSE_CLASS_10_MATHS_QUESTIONS_PART1,
    *CBSE_CLASS_10_MATHS_QUESTIONS_PART2,
    *CBSE_CLASS_10_SCIENCE_QUESTIONS_PART1,
    *CBSE_CLASS_10_SCIENCE_QUESTIONS_PART2,
]


def seed_cbse_class10_questions(db: Session, class_id: uuid.UUID) -> QuestionSeedOut:
    """Idempotently populate the prototype question bank with bulk lookups."""
    concept_rows = db.execute(
        select(Subject.code, Chapter.chapter_number, Concept.order_index, Concept.id)
        .join(Chapter, Chapter.subject_id == Subject.id)
        .join(Concept, Concept.chapter_id == Chapter.id)
        .where(Subject.class_id == class_id)
    ).all()
    concept_map = {
        (code, ch_num, order_idx): cid for code, ch_num, order_idx, cid in concept_rows
    }
    if not concept_map:
        return QuestionSeedOut(class_id=class_id, questions_created=0)

    existing_rows = db.execute(
        select(Question.concept_id, Question.prompt).where(
            Question.concept_id.in_(list(concept_map.values()))
        )
    ).all()
    existing_set = {(cid, prompt) for cid, prompt in existing_rows}

    created = 0
    for q_data in CBSE_CLASS_10_QUESTIONS:
        key = (q_data["subject_code"], q_data["chapter_number"], q_data["concept_order"])
        concept_id = concept_map.get(key)
        if concept_id is None or (concept_id, q_data["prompt"]) in existing_set:
            continue

        q_id = uuid.uuid4()
        question = Question(
            id=q_id,
            concept_id=concept_id,
            question_type=q_data["question_type"],
            difficulty=q_data["difficulty"],
            prompt=q_data["prompt"],
            correct_answer=q_data.get("correct_answer", {}),
            numeric_tolerance=q_data.get("numeric_tolerance", 0.01),
            explanation=q_data["explanation"],
            marks=q_data["marks"],
            is_active=True,
        )
        db.add(question)
        for idx, (label, text, is_corr) in enumerate(q_data.get("options", []), start=1):
            db.add(
                QuestionOption(
                    question_id=q_id,
                    option_label=label,
                    option_text=text,
                    is_correct=is_corr,
                    order_index=idx,
                )
            )
        existing_set.add((concept_id, q_data["prompt"]))
        created += 1

    db.commit()
    return QuestionSeedOut(class_id=class_id, questions_created=created)
