"""Enhanced Phase 20 CBSE Class 10 Chapter 1 baseline content (Maths & Science)."""

from typing import Any, Dict, List

from app.services.curriculum_content_helpers import build_concept, build_example, build_formula


CBSE_CLASS_10_CH1_SYLLABUS: List[Dict[str, Any]] = [
    {
        "subject_name": "Mathematics",
        "subject_code": "MATH-10",
        "description": "CBSE Class 10 Mathematics",
        "chapter_number": 1,
        "chapter_title": "Real Numbers",
        "glimpse": (
            "Explore the foundational properties of positive integers, unique prime factorization, "
            "HCF and LCM relationships, and proofs of irrationality."
        ),
        "learning_objectives": [
            "State and apply the Fundamental Theorem of Arithmetic.",
            "Compute HCF and LCM using prime factorization and verify HCF x LCM = a x b.",
            "Prove irrationality of numbers such as sqrt(2), sqrt(3), and sqrt(5).",
        ],
        "concepts": [
            build_concept(
                order_index=1,
                title="Fundamental Theorem of Arithmetic",
                simple_explanation=(
                    "Every composite number greater than 1 can be broken down into a unique product of "
                    "prime numbers, ignoring the order of the primes. Just as every chemical molecule has "
                    "a fixed atomic formula, every integer has one unique prime signature, making prime "
                    "factorization the backbone for testing divisibility and finding HCF/LCM."
                ),
                detailed_explanation=(
                    "1. Statement: Every composite positive integer n > 1 can be factorized as a product of "
                    "primes, and this factorization is unique apart from the order in which the prime factors appear.\n"
                    "2. Canonical Form: Writing primes in ascending order (p1 <= p2 <= ... <= pk) with exponents "
                    "gives a single standard representation, e.g. 140 = 2^2 x 5 x 7.\n"
                    "3. Trailing Zero Application: A number ends with digit 0 only if it is divisible by 10 = 2 x 5. "
                    "By uniqueness of prime factorization, 4^n = 2^(2n) and 6^n = 2^n x 3^n lack prime factor 5, "
                    "so they can never end with 0 for any natural number n.\n"
                    "4. Composite Proof Pattern: Sums like 7 x 11 x 13 + 13 simplify by factoring out 13 = 13 x 78, "
                    "giving more than two factors and proving the result is composite."
                ),
                examples=[
                    build_example(
                        "Prime Factorization via Factor Tree",
                        "Express 3825 as a product of its prime factors.",
                        [
                            "Given: Composite integer 3825.",
                            "Method: Divide successively by smallest prime factors (3, 3, 5, 5, 17).",
                            "3825 / 3 = 1275; 1275 / 3 = 425; 425 / 5 = 85; 85 / 5 = 17 (prime).",
                        ],
                        "3825 = 3^2 x 5^2 x 17",
                        "prime_factorization",
                    ),
                    build_example(
                        "Checking Trailing Digit Zero for 6^n",
                        "Check whether 6^n can end with the digit 0 for any natural number n.",
                        [
                            "Rule: Any integer ending with 0 must have both 2 and 5 as prime factors.",
                            "Factorize base 6: 6 = 2 x 3, so 6^n = (2 x 3)^n = 2^n x 3^n.",
                            "By Fundamental Theorem of Arithmetic, the only prime factors of 6^n are 2 and 3; 5 is absent.",
                        ],
                        "No, 6^n cannot end with digit 0 for any natural number n.",
                        "trailing_zero_test",
                    ),
                ],
                formulas_definitions=[
                    build_formula(
                        "theorem",
                        "Fundamental Theorem of Arithmetic",
                        "n = p1^a1 x p2^a2 x ... x pk^ak",
                        "n > 1 composite integer; p1 < p2 < ... < pk distinct primes; a_i positive integers.",
                    ),
                    build_formula(
                        "rule",
                        "Trailing Zero Divisibility Condition",
                        "n ends in 0 <=> 2 | n AND 5 | n (i.e., 10 | n)",
                        "Used in CBSE problems involving 4^n, 6^n, 12^n, or 15^n.",
                    ),
                ],
                important_points=[
                    "1 is neither prime nor composite.",
                    "2 is the smallest prime and the only even prime number.",
                    "Prime factorization is unique once primes are sorted in ascending order.",
                    "A number with factor pair (2 x 5) produces one trailing zero per pair.",
                ],
                quick_revision_bullets=[
                    "Composite integer > 1 factors uniquely into primes (order ignored).",
                    "Standard canonical form writes primes in ascending powers.",
                    "To end in 0, prime factorization must contain BOTH 2 and 5.",
                    "To prove an expression like 7x11x13+13 is composite, factor out a common term > 1.",
                    "2 is the only even prime; smallest composite number is 4.",
                ],
                common_mistakes=[
                    "Writing composite factors like 4 or 9 inside final prime factorization instead of 2^2 or 3^2.",
                    "Claiming 1 is a prime number.",
                    "Forgetting to quote uniqueness from the Fundamental Theorem of Arithmetic in 6^n proofs.",
                ],
                exam_preparation=[
                    "1–2 mark pattern: Express 140, 156, or 3825 as prime powers using a factor tree.",
                    "2–3 mark pattern: Prove 4^n or 6^n cannot end with digit 0, or explain why 7x11x13+13 is composite.",
                    "Writing tip: Always mention 'By uniqueness of Fundamental Theorem of Arithmetic' in proof conclusions.",
                ],
            ),
            build_concept(
                order_index=2,
                title="HCF and LCM",
                simple_explanation=(
                    "HCF (Highest Common Factor) finds the largest number dividing two or more numbers evenly, "
                    "while LCM (Least Common Multiple) finds the smallest number divisible by all of them. "
                    "Using prime powers turns messy division into a clear exponent comparison."
                ),
                detailed_explanation=(
                    "1. Prime Power Method:\n"
                    "   - Write each positive integer in prime-power form.\n"
                    "   - HCF = product of smallest powers of each COMMON prime factor present in every number.\n"
                    "   - LCM = product of greatest powers of EVERY prime factor involved across the numbers.\n"
                    "2. Two-Number Product Identity: For two positive integers a and b, HCF(a, b) x LCM(a, b) = a x b.\n"
                    "3. Important Limitation: For three numbers a, b, c, HCF(a,b,c) x LCM(a,b,c) != a x b x c in general.\n"
                    "4. Word Problem Translation: 'Maximum equal size/length/capacity' requires HCF; "
                    "'earliest simultaneous repetition/meeting time' requires LCM."
                ),
                examples=[
                    build_example(
                        "HCF, LCM and Product Rule Verification",
                        "Find HCF and LCM of 26 and 91, and verify HCF x LCM = 26 x 91.",
                        [
                            "Given: a = 26, b = 91.",
                            "Prime factorize: 26 = 2^1 x 13^1; 91 = 7^1 x 13^1.",
                            "HCF = smallest power of common prime 13 = 13.",
                            "LCM = greatest powers of all primes 2, 7, 13 = 2 x 7 x 13 = 182.",
                            "Verify: HCF x LCM = 13 x 182 = 2366; Product a x b = 26 x 91 = 2366.",
                        ],
                        "HCF = 13, LCM = 182; verified 13 x 182 = 26 x 91 = 2366.",
                        "hcf_lcm_identity",
                    ),
                    build_example(
                        "Finding Unknown Number Using HCF and LCM",
                        "Given HCF(306, 657) = 9, find LCM(306, 657).",
                        [
                            "Given: a = 306, b = 657, HCF(a, b) = 9.",
                            "Formula: LCM(a, b) = (a x b) / HCF(a, b).",
                            "Calculate: LCM = (306 x 657) / 9 = 34 x 657 = 22338.",
                        ],
                        "LCM(306, 657) = 22,338",
                        "unknown_lcm_from_hcf",
                    ),
                ],
                formulas_definitions=[
                    build_formula(
                        "formula",
                        "Two-Number HCF-LCM Identity",
                        "HCF(a, b) x LCM(a, b) = a x b",
                        "Valid ONLY for two positive integers a and b; fails in general for 3 integers.",
                    ),
                    build_formula(
                        "definition",
                        "Prime-Power HCF vs LCM",
                        "HCF = product of min powers of common primes | LCM = product of max powers of all primes",
                        "If two numbers share no common prime factor, they are coprime and HCF = 1.",
                    ),
                ],
                important_points=[
                    "HCF is always less than or equal to the smallest given number and always divides the LCM.",
                    "If no prime is common, HCF = 1 (coprime numbers) and LCM = product.",
                    "Product identity a x b = HCF x LCM holds strictly for two numbers only.",
                ],
                quick_revision_bullets=[
                    "HCF = smallest power of common primes; LCM = highest power of all primes.",
                    "HCF(a, b) x LCM(a, b) = a x b (two numbers only).",
                    "HCF always divides LCM completely without remainder.",
                    "Coprime integers have HCF = 1 (e.g. 8 and 15).",
                    "'Greatest tile/container/rows' -> HCF; 'bells tolling together/circular track' -> LCM.",
                ],
                common_mistakes=[
                    "Swapping min/max rules (taking largest power for HCF or common-only for LCM).",
                    "Applying HCF x LCM = a x b x c to three numbers.",
                    "Choosing HCF instead of LCM in simultaneous meeting-time word problems.",
                ],
                exam_preparation=[
                    "1-mark pattern: Find LCM when HCF and two numbers are given.",
                    "2–3 mark pattern: Circular track meeting time (Sonia/Ravi) or traffic-light/bell word problems.",
                    "Tip: Verify final answer by confirming HCF divides both numbers and LCM.",
                ],
            ),
            build_concept(
                order_index=3,
                title="Irrational Numbers",
                simple_explanation=(
                    "Irrational numbers such as sqrt(2), sqrt(3), and sqrt(5) have non-terminating, "
                    "non-repeating decimal expansions and cannot be written as p/q. Since we cannot test "
                    "infinitely many fractions, we prove irrationality cleanly by contradiction."
                ),
                detailed_explanation=(
                    "1. Key Divisibility Theorem: Let p be a prime number. If p divides a^2, then p divides a "
                    "(where a is a positive integer), because every prime factor of a^2 appears with doubled exponent.\n"
                    "2. Direct Proof Template (sqrt(2), sqrt(3), sqrt(5)):\n"
                    "   - Step 1: Assume sqrt(p) is rational, so sqrt(p) = a/b with coprime integers a, b (b != 0).\n"
                    "   - Step 2: Square both sides to obtain p*b^2 = a^2, showing p divides a^2 and therefore p divides a.\n"
                    "   - Step 3: Substitute a = p*c -> p*b^2 = p^2*c^2 -> b^2 = p*c^2, proving p also divides b.\n"
                    "   - Step 4: Thus a and b share prime factor p, contradicting gcd(a, b) = 1. Hence sqrt(p) is irrational.\n"
                    "3. Compound Forms (e.g. 3 + 2sqrt(5), 5 - sqrt(3)): Assume rational = a/b, isolate the radical "
                    "on one side, and show an irrational radical equals a rational expression—a contradiction."
                ),
                examples=[
                    build_example(
                        "Direct Proof: sqrt(2) Is Irrational",
                        "Prove that sqrt(2) is an irrational number.",
                        [
                            "Assume, to the contrary, that sqrt(2) is rational: sqrt(2) = a/b where a, b are coprime integers and b != 0.",
                            "Square both sides: 2 = a^2 / b^2 => a^2 = 2b^2.",
                            "Since 2 divides a^2 and 2 is prime, 2 divides a. Write a = 2c for some integer c.",
                            "Substitute a = 2c: (2c)^2 = 2b^2 => 4c^2 = 2b^2 => b^2 = 2c^2 => 2 divides b.",
                            "Hence 2 is a common factor of both a and b, contradicting that a and b are coprime.",
                        ],
                        "Our assumption is false; therefore sqrt(2) is irrational.",
                        "sqrt2_contradiction",
                    ),
                    build_example(
                        "Compound Proof: 3 + 2sqrt(5) Is Irrational",
                        "Prove that 3 + 2sqrt(5) is irrational, given that sqrt(5) is irrational.",
                        [
                            "Assume 3 + 2sqrt(5) is rational, so 3 + 2sqrt(5) = a/b where a, b are integers and b != 0.",
                            "Isolate sqrt(5): 2sqrt(5) = (a/b) - 3 = (a - 3b)/b.",
                            "Divide by 2: sqrt(5) = (a - 3b) / (2b).",
                            "Since a and b are integers and 2b != 0, (a - 3b)/(2b) is rational, implying sqrt(5) is rational.",
                            "This contradicts the given fact that sqrt(5) is irrational.",
                        ],
                        "Therefore, 3 + 2sqrt(5) is irrational.",
                        "compound_irrational_proof",
                    ),
                ],
                formulas_definitions=[
                    build_formula(
                        "theorem",
                        "Prime Divisibility Lemma",
                        "If prime p divides a^2, then p divides a (for positive integer a)",
                        "Justified by uniqueness of prime factorization in FTA.",
                    ),
                    build_formula(
                        "rule",
                        "Rational-Irrational Arithmetic Rule",
                        "Rational (+/-) Irrational = Irrational; Non-zero Rational (x/÷) Irrational = Irrational",
                        "Works for expressions like 5 - sqrt(3), 3sqrt(2), or 1/sqrt(2).",
                    ),
                ],
                important_points=[
                    "Coprime integers a and b have HCF(a, b) = 1.",
                    "Always state b != 0 and a, b are coprime integers in the first line of direct proofs.",
                    "For compound expressions like 3 + 2sqrt(5), do NOT square both sides; simply isolate the radical.",
                ],
                quick_revision_bullets=[
                    "Proofs use Proof by Contradiction assuming lowest-terms fraction a/b (coprime, b != 0).",
                    "If prime p divides a^2, then p divides a (applicable to p = 2, 3, 5).",
                    "Direct roots (sqrt(2), sqrt(3), sqrt(5)): square, put a = pc, prove p divides both a and b.",
                    "Compound forms (3 + 2sqrt(5)): isolate the surd so rational = irrational contradiction appears.",
                    "Sum/product of two irrationals CAN be rational (e.g. (2+sqrt(3)) + (2-sqrt(3)) = 4).",
                ],
                common_mistakes=[
                    "Forgetting to state 'a and b are coprime' at the start, making the contradiction incomplete.",
                    "Squaring compound forms like 3 + 2sqrt(5) instead of isolating sqrt(5), leaving a radical term.",
                    "Assuming product or sum of two irrationals is always irrational.",
                ],
                exam_preparation=[
                    "3-mark guaranteed board pattern: Prove sqrt(2), sqrt(3), or sqrt(5) is irrational.",
                    "2–3 mark pattern: Prove 5 - sqrt(3) or 3 + 2sqrt(5) is irrational.",
                    "Answer tip: Clearly highlight 'contradicts coprime assumption' in direct proofs.",
                ],
            ),
            build_concept(
                order_index=4,
                title="Euclid's Division Lemma (Optional Enrichment)",
                syllabus_status="enrichment",
                simple_explanation=(
                    "Optional enrichment outside the core rationalized CBSE board syllabus: dividing any "
                    "positive integer a by b yields a unique whole-number quotient q and remainder r smaller than b. "
                    "Repeating this division computes HCF step by step."
                ),
                detailed_explanation=(
                    "1. Status Note: Retained strictly as optional enrichment for mathematical foundation.\n"
                    "2. Statement: Given positive integers a and b, there exist unique whole numbers q and r "
                    "satisfying a = bq + r, with 0 <= r < b.\n"
                    "3. Euclid's Division Algorithm for HCF(a, b) with a > b:\n"
                    "   - Divide a by b to get a = bq + r.\n"
                    "   - If r = 0, then b is the HCF(a, b).\n"
                    "   - If r != 0, apply the lemma to (b, r) repeatedly until remainder becomes 0; the last non-zero divisor is HCF."
                ),
                examples=[
                    build_example(
                        "HCF via Euclid's Division Algorithm",
                        "Find HCF(135, 225) using Euclid's Division Algorithm.",
                        [
                            "Since 225 > 135, apply a = bq + r: 225 = 135 x 1 + 90.",
                            "Remainder 90 != 0, divide 135 by 90: 135 = 90 x 1 + 45.",
                            "Remainder 45 != 0, divide 90 by 45: 90 = 45 x 2 + 0.",
                            "Remainder is 0; the divisor at this step is 45.",
                        ],
                        "HCF(135, 225) = 45",
                        "euclid_algorithm_1",
                    ),
                    build_example(
                        "HCF(867, 255) Using Euclid's Steps",
                        "Find HCF of 867 and 255 using Euclid's Division Algorithm.",
                        [
                            "Step 1: 867 = 255 x 3 + 102.",
                            "Step 2: 255 = 102 x 2 + 51.",
                            "Step 3: 102 = 51 x 2 + 0.",
                            "Since remainder is 0, the final divisor 51 is the HCF.",
                        ],
                        "HCF(867, 255) = 51",
                        "euclid_algorithm_2",
                    ),
                ],
                formulas_definitions=[
                    build_formula(
                        "theorem",
                        "Euclid's Division Lemma (Enrichment)",
                        "a = bq + r,  where 0 <= r < b",
                        "a = dividend, b = divisor, q = quotient >= 0, r = remainder.",
                    ),
                    build_formula(
                        "rule",
                        "Euclid HCF Termination Rule",
                        "HCF(a, b) = HCF(b, r) until r = 0",
                        "Optional enrichment only—not required for core CBSE Class 10 board assessment.",
                    ),
                ],
                important_points=[
                    "Optional enrichment topic excluded from the rationalized core CBSE Class 10 syllabus.",
                    "Remainder r must satisfy strict inequality 0 <= r < b.",
                    "At termination (r = 0), the DIVISOR—not the quotient—is the HCF.",
                ],
                quick_revision_bullets=[
                    "Enrichment only (not tested in core CBSE Class 10 board exams).",
                    "Dividend = Divisor x Quotient + Remainder with 0 <= r < b.",
                    "Replace (a, b) with (b, r) until r = 0.",
                    "Last non-zero divisor gives HCF(a, b).",
                    "All integer parity forms (2q, 2q+1) follow from choosing divisor b = 2.",
                ],
                common_mistakes=[
                    "Reporting quotient q instead of divisor b as the HCF when r = 0.",
                    "Allowing negative remainder or remainder >= b.",
                ],
                exam_preparation=[
                    "Enrichment practice: Good for Olympiad/foundation integer divisibility problems.",
                ],
            ),
        ],
    },
    {
        "subject_name": "Science",
        "subject_code": "SCI-10",
        "description": "CBSE Class 10 Science",
        "chapter_number": 1,
        "chapter_title": "Chemical Reactions and Equations",
        "glimpse": (
            "Unit I — Chemical Substances: Nature & Behaviour (25 marks). Understand how substances "
            "transform during chemical reactions, how to write and balance chemical equations, classify "
            "reaction types, and recognize redox processes in daily life."
        ),
        "learning_objectives": [
            "Unit I — Chemical Substances: Nature & Behaviour (25 marks)",
            "Identify chemical changes and represent them using word and symbolic chemical equations.",
            "Balance chemical equations in accordance with the Law of Conservation of Mass.",
            "Classify reactions into combination, decomposition, displacement, double displacement, and redox.",
            "Explain corrosion and rancidity as everyday oxidation effects.",
        ],
        "concepts": [
            build_concept(
                order_index=1,
                title="Chemical Equations",
                simple_explanation=(
                    "A chemical equation is a symbolic shorthand showing which starting substances (reactants) "
                    "turn into which new substances (products). Instead of writing long sentences, chemists use "
                    "formulas, arrows, state symbols, and reaction conditions to convey the complete change clearly."
                ),
                detailed_explanation=(
                    "1. Identifying a Chemical Reaction: Observable indicators include change in state, change in "
                    "colour, evolution of a gas, formation of an insoluble precipitate, or temperature change.\n"
                    "2. Word vs Symbolic Equation: Reactants are written on the left-hand side (LHS) joined by '+' "
                    "and products on the right-hand side (RHS), separated by an arrow (->) pointing to products.\n"
                    "3. Physical State Symbols & Conditions: (s) solid, (l) liquid, (g) gas, and (aq) aqueous "
                    "(dissolved in water). Conditions like temperature (340 atm), heat (delta), catalyst, or "
                    "sunlight are placed above or below the arrow.\n"
                    "4. Skeletal Equation: A symbolic equation before balancing (e.g. Mg + O2 -> MgO) is skeletal "
                    "and must be balanced to satisfy conservation of mass."
                ),
                examples=[
                    build_example(
                        "Magnesium Ribbon Combustion",
                        "Represent the burning of magnesium ribbon in air with physical states and observations.",
                        [
                            "Observation: Clean Mg ribbon burns with a dazzling white flame forming white powder MgO.",
                            "Word equation: Magnesium + Oxygen -> Magnesium oxide.",
                            "Balanced symbolic equation with states: 2Mg(s) + O2(g) -> 2MgO(s).",
                        ],
                        "2Mg(s) + O2(g) -> 2MgO(s); white ash MgO forms with dazzling white light.",
                        "symbolic_equations",
                    ),
                    build_example(
                        "Zinc with Dilute Sulphuric Acid",
                        "Write the symbolic equation with state symbols when zinc granules react with dilute H2SO4.",
                        [
                            "Observation: Colourless H2 gas bubbles evolve and the flask feels warm (exothermic).",
                            "Equation: Zn(s) + H2SO4(aq) -> ZnSO4(aq) + H2(g).",
                        ],
                        "Zn(s) + H2SO4(aq) -> ZnSO4(aq) + H2(g)",
                        "zinc_acid_equation",
                    ),
                ],
                formulas_definitions=[
                    build_formula(
                        "definition",
                        "Reactants, Products & State Symbols",
                        "Reactants (LHS) --[Conditions]--> Products (RHS); states: (s), (l), (g), (aq)",
                        "(aq) means dissolved in water; upward arrow (↑) denotes gas; downward (↓) denotes precipitate.",
                    ),
                    build_formula(
                        "equation",
                        "Photosynthesis / Methanol Condition Notation",
                        "CO(g) + 2H2(g) --(340 atm)--> CH3OH(l)",
                        "Reaction pressure, temperature, or catalyst goes above/below the arrow.",
                    ),
                ],
                important_points=[
                    "Magnesium ribbon is rubbed with sandpaper before burning to remove the protective basic magnesium carbonate/oxide layer.",
                    "A chemical reaction creates new substances with different chemical properties.",
                    "State symbols make equations maximally informative when temperature/precipitates matter.",
                ],
                quick_revision_bullets=[
                    "Signs of reaction: colour change, gas evolution, precipitate, state change, heat change.",
                    "Reactants sit on LHS; products sit on RHS separated by '->'.",
                    "States: (s) solid, (l) liquid, (g) gas, (aq) aqueous solution.",
                    "Magnesium + Oxygen -> Magnesium oxide (dazzling white flame, white powder).",
                    "Lead nitrate + Potassium iodide -> yellow precipitate of PbI2 + KNO3.",
                ],
                common_mistakes=[
                    "Confusing (l) pure liquid (like H2O(l)) with (aq) aqueous solution (like HCl(aq)).",
                    "Forgetting to clean Mg ribbon reasoning in 1-mark NCERT questions.",
                ],
                exam_preparation=[
                    "1–2 mark NCERT classic: Why should Mg ribbon be cleaned before burning in air?",
                    "Observation question: State colour change when Pb(NO3)2(aq) mixes with KI(aq) (yellow PbI2 precipitate).",
                ],
            ),
            build_concept(
                order_index=2,
                title="Balancing Chemical Equations",
                simple_explanation=(
                    "Balancing a chemical equation means adjusting numbers in front of chemical formulas so "
                    "that every element has the exact same atom count on both sides. Since atoms are neither "
                    "created nor destroyed in a reaction, total mass stays conserved."
                ),
                detailed_explanation=(
                    "1. Law of Conservation of Mass: Matter cannot be created or destroyed in a chemical reaction, "
                    "so total mass (and atom count of each element) in products must equal reactants.\n"
                    "2. Hit-and-Trial Method Steps:\n"
                    "   - Step 1: Draw boxes around formulas—NEVER change subscripts inside formulas (e.g. changing H2O to H2O2 changes the substance!).\n"
                    "   - Step 2: List atom counts of every element on LHS and RHS.\n"
                    "   - Step 3: Start balancing the compound containing the maximum number of atoms.\n"
                    "   - Step 4: Balance remaining elements one by one using whole-number coefficients in front.\n"
                    "   - Step 5: Verify final atom counts and add state symbols."
                ),
                examples=[
                    build_example(
                        "Iron and Steam Equation",
                        "Balance: Fe + H2O -> Fe3O4 + H2",
                        [
                            "Start with Fe3O4 (most atoms): 4 O on RHS -> put 4 before H2O: Fe + 4H2O -> Fe3O4 + H2.",
                            "Balance H: 8 H on LHS -> put 4 before H2: Fe + 4H2O -> Fe3O4 + 4H2.",
                            "Balance Fe: 3 Fe on RHS -> put 3 before Fe.",
                            "Verify counts: Fe (3=3), H (8=8), O (4=4).",
                        ],
                        "3Fe(s) + 4H2O(g) -> Fe3O4(s) + 4H2(g)",
                        "balance_fe_steam",
                    ),
                    build_example(
                        "Thermal Decomposition of Lead Nitrate",
                        "Balance: Pb(NO3)2(s) -> PbO(s) + NO2(g) + O2(g)",
                        [
                            "Initial atoms (LHS): Pb=1, N=2, O=6. (RHS): Pb=1, N=1, O=5.",
                            "Multiply Pb(NO3)2 by 2 to make O even: 2Pb(NO3)2 -> 2PbO + 4NO2 + O2.",
                            "Verify counts: Pb (2=2), N (4=4), O (12 = 2 + 8 + 2 = 12).",
                        ],
                        "2Pb(NO3)2(s) --(Heat)--> 2PbO(s) + 4NO2(g) + O2(g)",
                        "balance_lead_nitrate",
                    ),
                ],
                formulas_definitions=[
                    build_formula(
                        "rule",
                        "Law of Conservation of Mass",
                        "Total atoms of element X (LHS) = Total atoms of element X (RHS)",
                        "Only stoichiometric coefficients in front of formulas may be changed.",
                    ),
                    build_formula(
                        "equation",
                        "Common Balanced Board Equation",
                        "2FeSO4(s) --(Heat)--> Fe2O3(s) + SO2(g) + SO3(g)",
                        "Green ferrous sulphate crystals turn reddish-brown with burning sulphur smell.",
                    ),
                ],
                important_points=[
                    "Never alter chemical subscripts while balancing (H2O cannot become H2O2).",
                    "Always start with the formula having the highest number of atoms.",
                    "Polyatomic ions unchanged on both sides (e.g. SO4^2-) can be balanced as one group.",
                ],
                quick_revision_bullets=[
                    "Balancing obeys Law of Conservation of Mass.",
                    "Adjust coefficients in front ONLY; never edit formula subscripts.",
                    "Start with the compound containing the maximum number of atoms.",
                    "3Fe + 4H2O -> Fe3O4 + 4H2 (iron + steam, NOT cold water).",
                    "2Pb(NO3)2 -> 2PbO + 4NO2 + O2 (brown NO2 fumes).",
                ],
                common_mistakes=[
                    "Changing formula subscripts (writing Fe3O4 or O3) instead of front coefficients.",
                    "Leaving fractional coefficients like (1/2)O2 without multiplying through to integers.",
                    "Miscounting atoms inside brackets such as Pb(NO3)2 (has 2 N and 6 O).",
                ],
                exam_preparation=[
                    "2–3 mark regular: Balance 2–3 word equations given as names (e.g. Barium chloride + Aluminium sulphate).",
                    "Always write state symbols when specifically asked to make the equation informative.",
                ],
            ),
            build_concept(
                order_index=3,
                title="Types of Chemical Reactions",
                simple_explanation=(
                    "Chemical reactions follow clear patterns: substances join together (combination), "
                    "break apart (decomposition), swap partners (displacement / double displacement), "
                    "or release/absorb heat (exothermic / endothermic)."
                ),
                detailed_explanation=(
                    "1. Combination (A + B -> AB): Two or more reactants form a single product, usually exothermic "
                    "(e.g. CaO(s) + H2O(l) -> Ca(OH)2(aq) + Heat). Used in whitewashing: Ca(OH)2 + CO2 -> CaCO3(s) + H2O.\n"
                    "2. Decomposition (AB -> A + B): Single reactant breaks down via Heat (thermal: CaCO3 -> CaO + CO2), "
                    "Electricity (electrolytic: 2H2O -> 2H2 + O2, H2:O2 volume = 2:1), or Light (photolytic: 2AgCl -> 2Ag + Cl2).\n"
                    "3. Displacement (A + BC -> AC + B): More reactive element displaces less reactive element (Fe + CuSO4 -> FeSO4 + Cu).\n"
                    "4. Double Displacement (AB + CD -> AD + CB): Mutual exchange of ions forming an insoluble precipitate (Na2SO4 + BaCl2 -> BaSO4↓ + 2NaCl).\n"
                    "5. Exothermic vs Endothermic: Respiration and natural gas burning release heat (exothermic); decomposition and photosynthesis absorb energy (endothermic)."
                ),
                examples=[
                    build_example(
                        "Displacement of Copper by Iron",
                        "What happens when clean iron nails are dipped in blue CuSO4 solution for 20 minutes?",
                        [
                            "Iron is more reactive than copper and displaces Cu2+ from CuSO4.",
                            "Balanced equation: Fe(s) + CuSO4(aq) -> FeSO4(aq) + Cu(s).",
                            "Observation: Blue CuSO4 fades to pale green FeSO4; brown Cu coats the iron nail.",
                        ],
                        "Blue turns pale green; reddish-brown Cu deposits on Fe nail.",
                        "displacement_fe_cuso4",
                    ),
                    build_example(
                        "Double Displacement (Precipitation)",
                        "Write balanced equation and observation when Na2SO4(aq) reacts with BaCl2(aq).",
                        [
                            "Ions Na+, SO4^2- and Ba2+, Cl- exchange partners.",
                            "Equation: Na2SO4(aq) + BaCl2(aq) -> BaSO4(s)↓ + 2NaCl(aq).",
                        ],
                        "White precipitate of Barium sulphate (BaSO4) forms immediately.",
                        "precipitation_baso4",
                    ),
                ],
                formulas_definitions=[
                    build_formula(
                        "equation",
                        "Three Decomposition Modes",
                        "Thermal: CaCO3->CaO+CO2 | Electrolytic: 2H2O->2H2+O2 | Photolytic: 2AgCl->2Ag+Cl2",
                        "AgCl (white -> grey) & AgBr (yellow -> grey) are used in black-and-white photography.",
                    ),
                    build_formula(
                        "equation",
                        "Whitewashing Reactions",
                        "CaO + H2O -> Ca(OH)2 (slaking);  Ca(OH)2 + CO2 -> CaCO3(s) + H2O (shiny finish)",
                        "Slaked lime reacts slowly with atmospheric CO2 over 2–3 days.",
                    ),
                ],
                important_points=[
                    "Respiration is an EXOTHERMIC reaction (glucose + O2 releases heat/ATP).",
                    "In electrolysis of water, Hydrogen volume at cathode is DOUBLE Oxygen volume at anode (2:1).",
                    "Silver halides (AgCl, AgBr) are kept in dark-coloured bottles to stop photolytic decomposition.",
                ],
                quick_revision_bullets=[
                    "Combination: single product; Decomposition: single reactant.",
                    "Decomposition requires energy (Heat / Electricity / Sunlight) -> generally endothermic.",
                    "Electrolysis of water gives 2 vol H2 (cathode) : 1 vol O2 (anode).",
                    "Fe + CuSO4 (blue) -> FeSO4 (pale green) + Cu (brown coating).",
                    "Na2SO4 + BaCl2 -> BaSO4(s) white precipitate + 2NaCl (double displacement).",
                ],
                common_mistakes=[
                    "Mixing up cathode (H2, 2 vol) and anode (O2, 1 vol) in water electrolysis.",
                    "Calling respiration endothermic (it is exothermic!).",
                    "Writing NaCl2 instead of NaCl or BaSO4 charge errors.",
                ],
                exam_preparation=[
                    "3-mark classic: Distinguish combination vs decomposition with one balanced equation each.",
                    "Activity question: Why is gas collected in one test tube double the other during electrolysis of water?",
                ],
            ),
            build_concept(
                order_index=4,
                title="Oxidation and Reduction",
                simple_explanation=(
                    "Oxidation means gaining oxygen or losing hydrogen, while reduction means losing oxygen "
                    "or gaining hydrogen. Because one reactant gives what the other takes, oxidation and "
                    "reduction always occur together as a 'redox' pair."
                ),
                detailed_explanation=(
                    "1. Definitions:\n"
                    "   - Oxidation: Addition of O2 or removal of H2 (or loss of electrons).\n"
                    "   - Reduction: Removal of O2 or addition of H2 (or gain of electrons).\n"
                    "2. Oxidizing vs Reducing Agent (ALWAYS chosen from LHS reactants!):\n"
                    "   - Oxidizing Agent supplies oxygen / causes oxidation and ITSELF gets reduced.\n"
                    "   - Reducing Agent removes oxygen / supplies hydrogen and ITSELF gets oxidized.\n"
                    "3. Everyday Oxidation Effects:\n"
                    "   - Corrosion: Slow attack of O2, moisture, and acids on metals (iron -> reddish-brown Fe2O3.xH2O rust; copper -> green CuCO3; silver -> black Ag2S).\n"
                    "   - Rancidity: Aerial oxidation of oils and fats causing bad smell and taste; prevented by refrigeration, airtight containers, antioxidants (BHA/BHT), or flushing chip packets with unreactive Nitrogen gas."
                ),
                examples=[
                    build_example(
                        "Redox Reaction Analysis (CuO + H2)",
                        "In CuO(s) + H2(g) --(Heat)--> Cu(s) + H2O(l), identify oxidized/reduced substances and agents.",
                        [
                            "Observation: Black CuO powder turns reddish-brown metallic copper.",
                            "CuO loses oxygen to form Cu -> CuO is reduced.",
                            "H2 gains oxygen to form H2O -> H2 is oxidized.",
                            "Agents (always from LHS): CuO is the oxidizing agent; H2 is the reducing agent.",
                        ],
                        "Oxidized: H2 | Reduced: CuO | Oxidizing Agent: CuO | Reducing Agent: H2",
                        "redox_cuo_h2",
                    ),
                    build_example(
                        "Manganese Dioxide & HCl Redox",
                        "Identify oxidized species and oxidizing agent in MnO2 + 4HCl -> MnCl2 + 2H2O + Cl2.",
                        [
                            "MnO2 loses oxygen -> MnCl2, so MnO2 is reduced (acts as Oxidizing Agent).",
                            "HCl loses hydrogen -> Cl2, so HCl is oxidized (acts as Reducing Agent).",
                        ],
                        "Oxidized: HCl | Reduced: MnO2 | Oxidizing Agent: MnO2 | Reducing Agent: HCl",
                        "redox_mno2_hcl",
                    ),
                ],
                formulas_definitions=[
                    build_formula(
                        "definition",
                        "Oxidation vs Reduction",
                        "Oxidation = +O / -H  |  Reduction = -O / +H",
                        "Both occur simultaneously inside every redox reaction.",
                    ),
                    build_formula(
                        "rule",
                        "Agent Identification Rule",
                        "Oxidizing agent gets REDUCED; Reducing agent gets OXIDIZED (pick from LHS reactants)",
                        "Never name a RHS product as the oxidizing/reducing agent!",
                    ),
                ],
                important_points=[
                    "Always name oxidized substance, reduced substance, oxidizing agent, and reducing agent from LHS reactants only.",
                    "Chip manufacturers flush snack bags with Nitrogen (N2) to displace O2 and prevent rancidity.",
                    "2Cu + O2 --(Heat)--> 2CuO forms black copper(II) oxide (oxidation); passing H2 reverses it.",
                ],
                quick_revision_bullets=[
                    "Oxidation: gain O or lose H; Reduction: lose O or gain H.",
                    "Redox = Oxidation + Reduction happening together.",
                    "Oxidizing agent gets reduced; Reducing agent gets oxidized (LHS reactants only).",
                    "Corrosion: Iron (rust brown), Copper (green coating), Silver (black Ag2S tarnish).",
                    "Rancidity prevention: N2 flushing in chip packets, antioxidants, airtight jars, refrigeration.",
                ],
                common_mistakes=[
                    "Naming a product on the RHS (like Cu or H2O) instead of the reactant (CuO or H2) as oxidized/reduced/agent.",
                    "Confusing which agent gets oxidized vs reduced.",
                ],
                exam_preparation=[
                    "3-mark pattern: Given ZnO + C -> Zn + CO or CuO + H2 -> Cu + H2O, list all 4 redox quantities.",
                    "1-mark classic: Why are packets of potato chips flushed with Nitrogen gas?",
                ],
            ),
        ],
    },
]
