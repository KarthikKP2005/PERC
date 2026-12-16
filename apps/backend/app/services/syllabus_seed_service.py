import uuid
from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Chapter, Concept, LearningMaterial, SchoolClass, Subject
from app.schemas.academic import SyllabusInitOut

CBSE_CLASS_10_SYLLABUS = [
    {
        "subject_name": "Mathematics",
        "subject_code": "MATH-10",
        "description": "CBSE Class 10 Mathematics",
        "chapter_number": 1,
        "chapter_title": "Real Numbers",
        "glimpse": (
            "Explore the foundational properties of positive integers, unique prime "
            "factorization, HCF/LCM relationships, and proofs of irrationality."
        ),
        "learning_objectives": [
            "State and apply the Fundamental Theorem of Arithmetic.",
            "Compute HCF and LCM using prime factorization and verify HCF x LCM = a x b.",
            "Prove irrationality of numbers such as sqrt(2), sqrt(3), and sqrt(5).",
        ],
        "concepts": [
            {
                "order_index": 1,
                "title": "Fundamental Theorem of Arithmetic",
                "syllabus_status": "active",
                "simple_explanation": (
                    "Every composite number can be broken down into a unique product of prime numbers, "
                    "ignoring the order of the factors—just like every molecule has a unique atomic formula."
                ),
                "detailed_explanation": (
                    "The Fundamental Theorem of Arithmetic (FTA) states that every composite integer greater than 1 "
                    "can be expressed (factorized) as a product of primes, and this prime factorization is unique "
                    "apart from the order in which the prime factors occur.\n\n"
                    "In practice, writing primes in ascending order (for example, 140 = 2^2 x 5 x 7) gives a single "
                    "canonical representation. A key CBSE application is testing whether exponential numbers like 4^n "
                    "or 6^n can end with the digit 0: a number ends in 0 only if it is divisible by 10 = 2 x 5, so both "
                    "2 and 5 must appear in its prime factorization."
                ),
                "examples": [
                    {
                        "title": "Prime Factorization Using Factor Tree",
                        "problem": "Express 140 as a product of its prime factors.",
                        "steps": [
                            "Divide 140 by the smallest prime 2: 140 = 2 x 70.",
                            "Divide 70 by 2: 70 = 2 x 35.",
                            "35 is not divisible by 2 or 3; divide by 5: 35 = 5 x 7.",
                            "7 is prime, so stop and group repeated primes using exponents."
                        ],
                        "solution": "140 = 2^2 x 5 x 7",
                        "concept_tag": "prime_factorization"
                    },
                    {
                        "title": "Checking Trailing Zero Condition",
                        "problem": "Check whether 6^n can end with the digit 0 for any natural number n.",
                        "steps": [
                            "If a number ends with 0, it must be divisible by 10 = 2 x 5.",
                            "Write the prime factorization of the base: 6 = 2 x 3, so 6^n = (2 x 3)^n = 2^n x 3^n.",
                            "By the Fundamental Theorem of Arithmetic, the only primes in 6^n are 2 and 3.",
                            "Since prime 5 is absent, 6^n is never divisible by 5."
                        ],
                        "solution": "No, 6^n cannot end with the digit 0 for any natural number n.",
                        "concept_tag": "fta_application"
                    }
                ],
                "formulas_definitions": [
                    {
                        "kind": "theorem",
                        "label": "Fundamental Theorem of Arithmetic",
                        "expression": "n = p1^a1 x p2^a2 x ... x pk^ak",
                        "notes": "Every composite number > 1 has a unique prime factorization (ignoring factor order)."
                    },
                    {
                        "kind": "rule",
                        "label": "Trailing Zero Test",
                        "expression": "Ends in 0 <=> both 2 and 5 divide n",
                        "notes": "Used to test powers such as 4^n, 6^n, and 12^n."
                    }
                ],
                "quick_revision_notes": (
                    "• Composite > 1 = unique product of primes (ascending order).\n"
                    "• A number ends with digit 0 only if its prime factors include BOTH 2 and 5.\n"
                    "• Composite check: factor out a common term to show > 2 factors (e.g., 7x11x13 + 13 = 13x78)."
                ),
            },
            {
                "order_index": 2,
                "title": "HCF and LCM",
                "syllabus_status": "active",
                "simple_explanation": (
                    "HCF picks the smallest power of common prime factors, while LCM picks the largest "
                    "power of every prime factor appearing in the numbers."
                ),
                "detailed_explanation": (
                    "Prime factorization makes finding HCF and LCM systematic:\n"
                    "1. Express each positive integer as a product of prime powers.\n"
                    "2. HCF (Highest Common Factor) = product of the smallest power of each COMMON prime factor.\n"
                    "3. LCM (Least Common Multiple) = product of the greatest power of EACH prime factor involved.\n\n"
                    "Important identity: For any two positive integers a and b, HCF(a, b) x LCM(a, b) = a x b. "
                    "Warning: This product identity holds ONLY for two numbers—it does NOT generally hold for three numbers."
                ),
                "examples": [
                    {
                        "title": "HCF, LCM and Product Verification",
                        "problem": "Find the HCF and LCM of 26 and 91, and verify HCF x LCM = product of the two numbers.",
                        "steps": [
                            "Prime factorize both numbers: 26 = 2^1 x 13^1 and 91 = 7^1 x 13^1.",
                            "Identify common prime factors with smallest power: only 13^1 -> HCF = 13.",
                            "Take greatest power of every prime (2, 7, 13): LCM = 2 x 7 x 13 = 182.",
                            "Verify: HCF x LCM = 13 x 182 = 2366, and 26 x 91 = 2366."
                        ],
                        "solution": "HCF = 13, LCM = 182; verified 13 x 182 = 26 x 91 = 2366.",
                        "concept_tag": "hcf_lcm_identity"
                    },
                    {
                        "title": "Word Problem (Meeting Time)",
                        "problem": "Sonia takes 18 minutes and Ravi takes 12 minutes to run one round of a circular track. When will they meet again at the starting point?",
                        "steps": [
                            "They meet together after a time that is a multiple of both 18 and 12 (the smallest such time is LCM).",
                            "18 = 2 x 3^2 and 12 = 2^2 x 3.",
                            "LCM(18, 12) = 2^2 x 3^2 = 4 x 9 = 36."
                        ],
                        "solution": "They will meet again at the starting point after 36 minutes.",
                        "concept_tag": "lcm_word_problem"
                    }
                ],
                "formulas_definitions": [
                    {
                        "kind": "formula",
                        "label": "Two-Number HCF-LCM Identity",
                        "expression": "HCF(a, b) x LCM(a, b) = a x b",
                        "notes": "Valid for any two positive integers a and b (not valid for 3 numbers)."
                    },
                    {
                        "kind": "definition",
                        "label": "HCF vs LCM Rule",
                        "expression": "HCF = min(common prime powers); LCM = max(all prime powers)",
                        "notes": "If no prime is common, HCF = 1 (co-prime numbers)."
                    }
                ],
                "quick_revision_notes": (
                    "• HCF = smallest power of common primes; LCM = greatest power of all primes.\n"
                    "• HCF(a, b) x LCM(a, b) = a x b (two numbers only).\n"
                    "• Word problems asking 'maximum equal size/groups' -> HCF; 'next simultaneous event' -> LCM."
                ),
            },
            {
                "order_index": 3,
                "title": "Irrational Numbers",
                "syllabus_status": "active",
                "simple_explanation": (
                    "Irrational numbers like sqrt(2) and sqrt(3) cannot be written as an exact fraction p/q "
                    "of integers; we prove this by showing the opposite assumption creates a logical contradiction."
                ),
                "detailed_explanation": (
                    "A real number is rational if it can be written as p/q where p and q are co-prime integers and q != 0. "
                    "To prove sqrt(p) is irrational (for prime p), CBSE relies on a fundamental theorem:\n"
                    "Theorem: Let p be a prime number. If p divides a^2, then p divides a (where a is a positive integer).\n\n"
                    "Proof by Contradiction: Assume sqrt(p) = a/b with gcd(a, b) = 1. Squaring gives p*b^2 = a^2, so p divides a^2 "
                    "and hence p divides a. Writing a = p*c yields b^2 = p*c^2, so p also divides b. Thus a and b share factor p, "
                    "contradicting that they are co-prime."
                ),
                "examples": [
                    {
                        "title": "Proof That sqrt(2) Is Irrational",
                        "problem": "Prove that sqrt(2) is an irrational number.",
                        "steps": [
                            "Suppose, to the contrary, that sqrt(2) is rational: sqrt(2) = a/b where a, b are co-prime integers and b != 0.",
                            "Square both sides: 2 = a^2 / b^2 => a^2 = 2b^2.",
                            "Since 2 divides a^2 and 2 is prime, 2 divides a. Let a = 2c for some integer c.",
                            "Substitute a = 2c: (2c)^2 = 2b^2 => 4c^2 = 2b^2 => b^2 = 2c^2, so 2 divides b.",
                            "Both a and b have common factor 2, contradicting that a and b are co-prime."
                        ],
                        "solution": "Our assumption is false; therefore sqrt(2) is irrational.",
                        "concept_tag": "irrational_proof"
                    },
                    {
                        "title": "Compound Irrationality (3 + 2sqrt(5))",
                        "problem": "Prove that 3 + 2sqrt(5) is irrational, given that sqrt(5) is irrational.",
                        "steps": [
                            "Assume 3 + 2sqrt(5) = a/b is rational (a, b integers, b != 0).",
                            "Rearrange to isolate sqrt(5): 2sqrt(5) = (a/b) - 3 = (a - 3b)/b.",
                            "Divide by 2: sqrt(5) = (a - 3b) / (2b).",
                            "Since a and b are integers, (a - 3b)/(2b) is rational, implying sqrt(5) is rational—a contradiction."
                        ],
                        "solution": "Therefore, 3 + 2sqrt(5) is irrational.",
                        "concept_tag": "compound_irrational"
                    }
                ],
                "formulas_definitions": [
                    {
                        "kind": "theorem",
                        "label": "Prime Divisibility Lemma",
                        "expression": "If prime p | a^2, then p | a",
                        "notes": "Core step in proving sqrt(2), sqrt(3), sqrt(5) are irrational."
                    },
                    {
                        "kind": "rule",
                        "label": "Rational-Irrational Closure",
                        "expression": "Non-zero rational +/- or x/÷ irrational = irrational",
                        "notes": "Isolate the radical on one side to expose the contradiction cleanly."
                    }
                ],
                "quick_revision_notes": (
                    "• Always start by assuming a/b in lowest terms (a, b co-prime, b != 0).\n"
                    "• For standalone roots (sqrt(2), sqrt(3), sqrt(5)): square both sides and show p divides both a and b.\n"
                    "• For compound expressions (5 - sqrt(3), 3 + 2sqrt(5)): isolate the surd on one side."
                ),
            },
            {
                "order_index": 4,
                "title": "Euclid's Division Lemma (Optional Enrichment)",
                "syllabus_status": "enrichment",
                "simple_explanation": (
                    "Optional enrichment topic: dividing any positive integer a by b gives a unique whole-number "
                    "quotient q and a remainder r smaller than b."
                ),
                "detailed_explanation": (
                    "Note: Removed from the rationalized core CBSE Class 10 board syllabus and included here strictly as "
                    "optional enrichment for deeper number theory foundations.\n\n"
                    "Euclid's Division Lemma states that given positive integers a and b, there exist unique integers q and r "
                    "satisfying a = bq + r, where 0 <= r < b. Repeating this step with (b, r) until remainder r = 0 produces "
                    "Euclid's Division Algorithm for computing HCF(a, b)."
                ),
                "examples": [
                    {
                        "title": "HCF Using Euclid's Division Algorithm",
                        "problem": "Find the HCF of 135 and 225 using Euclid's Division Algorithm.",
                        "steps": [
                            "Since 225 > 135, apply division lemma: 225 = 135 x 1 + 90.",
                            "Remainder 90 != 0, so divide 135 by 90: 135 = 90 x 1 + 45.",
                            "Remainder 45 != 0, so divide 90 by 45: 90 = 45 x 2 + 0.",
                            "The remainder is now 0; the last divisor is 45."
                        ],
                        "solution": "HCF(135, 225) = 45.",
                        "concept_tag": "euclid_enrichment"
                    }
                ],
                "formulas_definitions": [
                    {
                        "kind": "theorem",
                        "label": "Euclid's Division Lemma (Enrichment)",
                        "expression": "a = bq + r,  0 <= r < b",
                        "notes": "Optional enrichment only; not tested in core CBSE Class 10 board exams."
                    }
                ],
                "quick_revision_notes": (
                    "• Optional enrichment only (excluded from rationalized CBSE Class 10 core syllabus).\n"
                    "• Replace (a, b) with (b, r) repeatedly until r = 0; final divisor is the HCF."
                ),
            },
        ],
    },
    {
        "subject_name": "Science",
        "subject_code": "SCI-10",
        "description": "CBSE Class 10 Science",
        "chapter_number": 1,
        "chapter_title": "Chemical Reactions and Equations",
        "glimpse": (
            "Understand how substances transform during chemical reactions, how to write and balance "
            "chemical equations, classify reaction types, and recognize redox processes in daily life."
        ),
        "learning_objectives": [
            "Identify chemical changes and represent them using word and symbolic chemical equations.",
            "Balance chemical equations in accordance with the Law of Conservation of Mass.",
            "Classify reactions into combination, decomposition, displacement, double displacement, and redox.",
            "Explain corrosion and rancidity as everyday oxidation effects.",
        ],
        "concepts": [
            {
                "order_index": 1,
                "title": "Chemical Equations",
                "syllabus_status": "active",
                "simple_explanation": (
                    "A chemical equation is a concise recipe using element symbols and formulas to show "
                    "what substances react (reactants) and what new substances form (products)."
                ),
                "detailed_explanation": (
                    "A chemical reaction occurs when substances undergo a permanent chemical change. Key indicators "
                    "include change in state, change in colour, evolution of a gas, formation of a precipitate, or "
                    "change in temperature.\n\n"
                    "Instead of long word equations, chemists write symbolic equations with reactants on the LHS, "
                    "products on the RHS, an arrow (->) showing reaction direction, and physical state symbols: "
                    "(s) solid, (l) liquid, (g) gas, and (aq) aqueous solution."
                ),
                "examples": [
                    {
                        "title": "Word to Symbolic Skeletal Equation",
                        "problem": "Represent the burning of magnesium ribbon in air as a symbolic chemical equation.",
                        "steps": [
                            "Write the word equation: Magnesium + Oxygen -> Magnesium oxide.",
                            "Replace substance names with chemical formulas: Mg + O2 -> MgO.",
                            "Add physical states: Mg(s) + O2(g) -> MgO(s) (skeletal before balancing)."
                        ],
                        "solution": "Mg(s) + O2(g) -> MgO(s) (balanced: 2Mg + O2 -> 2MgO)",
                        "concept_tag": "symbolic_equations"
                    }
                ],
                "formulas_definitions": [
                    {
                        "kind": "definition",
                        "label": "Reactants & Products",
                        "expression": "Reactants (LHS) --[conditions]--> Products (RHS)",
                        "notes": "Reaction conditions (heat Δ, catalyst, sunlight) are written above/below the arrow."
                    },
                    {
                        "kind": "rule",
                        "label": "Physical State Notations",
                        "expression": "(s) solid | (l) liquid | (g) gas | (aq) dissolved in water",
                        "notes": "Included to make chemical equations completely informative."
                    }
                ],
                "quick_revision_notes": (
                    "• Indicators of reaction: state change, colour change, gas evolution, temperature change, precipitate.\n"
                    "• Clean magnesium ribbon with sandpaper before burning to remove the MgO surface layer.\n"
                    "• Skeletal equation = unbalanced symbolic equation."
                ),
            },
            {
                "order_index": 2,
                "title": "Balancing Chemical Equations",
                "syllabus_status": "active",
                "simple_explanation": (
                    "Balancing ensures the exact same number of atoms of each element appear before and after "
                    "the reaction—atoms are rearranged, never created or destroyed."
                ),
                "detailed_explanation": (
                    "By the Law of Conservation of Mass, total mass of products equals total mass of reactants, so the "
                    "atom count of every element must match on both sides.\n\n"
                    "Hit-and-Trial Balancing Method:\n"
                    "1. Draw imaginary boxes around formulas—NEVER change subscripts inside a formula.\n"
                    "2. List atom counts on LHS and RHS.\n"
                    "3. Start balancing the compound with the maximum number of atoms.\n"
                    "4. Adjust stoichiometric coefficients until every element is equal, then add state symbols."
                ),
                "examples": [
                    {
                        "title": "Balancing Steam Passing Over Iron",
                        "problem": "Balance the chemical equation: Fe + H2O -> Fe3O4 + H2",
                        "steps": [
                            "Count atoms: LHS has Fe=1, H=2, O=1; RHS has Fe=3, H=2, O=4.",
                            "Balance O first (largest count in Fe3O4): place coefficient 4 before H2O -> Fe + 4H2O -> Fe3O4 + H2.",
                            "Now H on LHS = 8, RHS = 2; place 4 before H2 -> Fe + 4H2O -> Fe3O4 + 4H2.",
                            "Balance Fe (LHS = 1, RHS = 3): place 3 before Fe."
                        ],
                        "solution": "3Fe(s) + 4H2O(g) -> Fe3O4(s) + 4H2(g)",
                        "concept_tag": "balancing_equations"
                    }
                ],
                "formulas_definitions": [
                    {
                        "kind": "theorem",
                        "label": "Law of Conservation of Mass",
                        "expression": "Sum of atoms(LHS) = Sum of atoms(RHS) for every element",
                        "notes": "Only stoichiometric coefficients in front of formulas may be changed."
                    }
                ],
                "quick_revision_notes": (
                    "• NEVER change formula subscripts (e.g., H2O cannot become H2O2).\n"
                    "• Start with the formula containing the largest number of atoms.\n"
                    "• Double-check atom counts for all elements plus reaction conditions at the end."
                ),
            },
            {
                "order_index": 3,
                "title": "Types of Chemical Reactions",
                "syllabus_status": "active",
                "simple_explanation": (
                    "Chemical reactions fall into clear patterns based on whether substances join together, "
                    "break apart, swap partners, or release/absorb heat."
                ),
                "detailed_explanation": (
                    "1. Combination: Two or more reactants form one single product (e.g., CaO + H2O -> Ca(OH)2 + Heat).\n"
                    "2. Decomposition: One reactant splits into simpler products via heat (thermal), electricity (electrolytic), "
                    "or sunlight (photolytic, e.g., 2AgCl -> 2Ag + Cl2).\n"
                    "3. Displacement: A more reactive element displaces a less reactive one from its salt solution.\n"
                    "4. Double Displacement: Exchange of ions between two reactants, often yielding an insoluble precipitate.\n"
                    "5. Exothermic vs Endothermic: Exothermic releases heat (e.g., respiration); endothermic absorbs energy."
                ),
                "examples": [
                    {
                        "title": "Iron Nail in Copper Sulphate (Displacement)",
                        "problem": "Explain what happens when an iron nail is dipped in blue CuSO4(aq) solution.",
                        "steps": [
                            "Iron is more reactive than copper in the reactivity series.",
                            "Iron displaces copper from CuSO4, forming pale green FeSO4(aq) and reddish-brown Cu deposit.",
                            "Equation: Fe(s) + CuSO4(aq) -> FeSO4(aq) + Cu(s)."
                        ],
                        "solution": "Displacement reaction: blue solution fades to pale green and nail gets a brownish copper coat.",
                        "concept_tag": "displacement_reaction"
                    },
                    {
                        "title": "Precipitation Reaction (Double Displacement)",
                        "problem": "Identify the reaction type: Na2SO4(aq) + BaCl2(aq) -> BaSO4(s) + 2NaCl(aq)",
                        "steps": [
                            "SO4^2- and Cl^- ions exchange partners between Na+ and Ba2+.",
                            "White insoluble precipitate of barium sulphate (BaSO4) settles out."
                        ],
                        "solution": "Double displacement and precipitation reaction.",
                        "concept_tag": "double_displacement"
                    }
                ],
                "formulas_definitions": [
                    {
                        "kind": "formula",
                        "label": "Reaction Pattern Summary",
                        "expression": "Comb: A+B->AB | Decomp: AB->A+B | Disp: A+BC->AC+B | Dbl: AB+CD->AD+CB",
                        "notes": "Decompositions absorb energy (endothermic); most combinations & respiration are exothermic."
                    }
                ],
                "quick_revision_notes": (
                    "• Photolytic decomposition: 2AgCl / 2AgBr in sunlight (used in black-and-white photography).\n"
                    "• Whitewashing: CaO + H2O -> Ca(OH)2; Ca(OH)2 + CO2 -> CaCO3 (shiny finish).\n"
                    "• Precipitate = insoluble solid formed in double displacement."
                ),
            },
            {
                "order_index": 4,
                "title": "Oxidation and Reduction",
                "syllabus_status": "active",
                "simple_explanation": (
                    "Oxidation means gaining oxygen or losing hydrogen; reduction means losing oxygen or gaining "
                    "hydrogen. When both happen together, it is a redox reaction."
                ),
                "detailed_explanation": (
                    "In a redox reaction, one reactant loses oxygen (is reduced) while the other gains oxygen (is oxidized). "
                    "Crucially, the substance that gets reduced acts as the Oxidizing Agent, and the substance that gets "
                    "oxidized acts as the Reducing Agent.\n\n"
                    "Everyday Effects of Oxidation:\n"
                    "• Corrosion: Gradual attack on metals by moisture/air/acids (rusting of iron, black Ag2S on silver, green coating on copper).\n"
                    "• Rancidity: Oxidation of fats and oils causing foul smell/taste—prevented by antioxidants, airtight containers, refrigeration, or flushing chip bags with nitrogen gas."
                ),
                "examples": [
                    {
                        "title": "Identifying Oxidized, Reduced & Agents",
                        "problem": "In CuO(s) + H2(g) --Heat--> Cu(s) + H2O(l), identify the oxidized substance, reduced substance, oxidizing agent, and reducing agent.",
                        "steps": [
                            "Check oxygen change on CuO: CuO loses oxygen to become Cu -> CuO is reduced.",
                            "Check oxygen change on H2: H2 gains oxygen to become H2O -> H2 is oxidized.",
                            "The substance reduced (CuO) supplies oxygen -> Oxidizing agent = CuO.",
                            "The substance oxidized (H2) removes oxygen -> Reducing agent = H2."
                        ],
                        "solution": "Oxidized: H2 | Reduced: CuO | Oxidizing agent: CuO | Reducing agent: H2.",
                        "concept_tag": "redox_analysis"
                    }
                ],
                "formulas_definitions": [
                    {
                        "kind": "definition",
                        "label": "Oxidation & Reduction",
                        "expression": "Oxidation = +O / -H | Reduction = -O / +H",
                        "notes": "Redox = Reduction + Oxidation occurring simultaneously."
                    },
                    {
                        "kind": "rule",
                        "label": "Agents Rule",
                        "expression": "Oxidizing Agent -> gets reduced | Reducing Agent -> gets oxidized",
                        "notes": "Always identify agents from the reactant side (LHS)."
                    }
                ],
                "quick_revision_notes": (
                    "• Both oxidized/reduced species and agents are named from the REACTANT side.\n"
                    "• Corrosion: Fe rust (reddish-brown), Cu (green basic carbonate), Ag (black Ag2S).\n"
                    "• Rancidity prevention: Nitrogen flushing in snack packets, antioxidants, airtight jars."
                ),
            },
        ],
    },
]


def initialize_cbse_class10_syllabus(
    db: Session,
    class_id: uuid.UUID,
    uploaded_by: Optional[uuid.UUID] = None,
) -> SyllabusInitOut:
    """Idempotently seed CBSE Class 10 Mathematics and Science Chapter 1 & concepts."""
    school_class = db.get(SchoolClass, class_id)
    if school_class is None:
        raise ValueError("Target class not found.")

    subjects_created = 0
    chapters_created = 0
    concepts_created = 0

    for item in CBSE_CLASS_10_SYLLABUS:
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

        for c_data in item["concepts"]:
            existing_concept = db.scalar(
                select(Concept).where(
                    Concept.chapter_id == chapter.id,
                    Concept.order_index == c_data["order_index"],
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

        if uploaded_by is not None:
            default_mat_title = f"{item['chapter_title']} — Core Study & Formula Sheet"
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
                            f"Chapter Summary ({item['subject_name']}): {item['glimpse']}\n"
                            + "\n".join(f"- {obj}" for obj in item["learning_objectives"])
                        ),
                        is_published=True,
                    )
                )

    db.commit()
    return SyllabusInitOut(
        class_id=class_id,
        subjects_created=subjects_created,
        chapters_created=chapters_created,
        concepts_created=concepts_created,
    )
