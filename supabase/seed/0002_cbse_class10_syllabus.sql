-- ==============================================================================
-- PERC Seed 0002: CBSE Class 10 Mathematics & Science Syllabus (Day 2 & Day 3)
-- Note: Euclid's Division Lemma is tagged 'enrichment' (not core syllabus).
-- ==============================================================================

INSERT INTO public.chapters (id, subject_id, chapter_number, title, glimpse, learning_objectives, is_published, is_active)
VALUES
    (
        '30000000-0000-0000-0000-000000000001',
        '20000000-0000-0000-0000-000000000001',
        1,
        'Real Numbers',
        'Explore the foundational properties of positive integers, unique prime factorization, HCF/LCM relationships, and proofs of irrationality.',
        '["State and apply the Fundamental Theorem of Arithmetic.", "Compute HCF and LCM using prime factorization and verify HCF x LCM = a x b.", "Prove irrationality of numbers such as sqrt(2), sqrt(3), and sqrt(5)."]'::jsonb,
        TRUE,
        TRUE
    ),
    (
        '30000000-0000-0000-0000-000000000002',
        '20000000-0000-0000-0000-000000000002',
        1,
        'Chemical Reactions and Equations',
        'Understand how substances transform during chemical reactions, how to write and balance chemical equations, classify reaction types, and recognize redox processes in daily life.',
        '["Identify chemical changes and represent them using word and symbolic chemical equations.", "Balance chemical equations in accordance with the Law of Conservation of Mass.", "Classify reactions into combination, decomposition, displacement, double displacement, and redox.", "Explain corrosion and rancidity as everyday oxidation effects."]'::jsonb,
        TRUE,
        TRUE
    )
ON CONFLICT (subject_id, chapter_number) DO NOTHING;

INSERT INTO public.concepts (
    chapter_id, order_index, title, simple_explanation, detailed_explanation,
    examples, formulas_definitions, quick_revision_notes, syllabus_status, is_active
)
VALUES
    (
        '30000000-0000-0000-0000-000000000001', 1, 'Fundamental Theorem of Arithmetic',
        'Every composite number can be broken down into a unique product of prime numbers, ignoring factor order.',
        'Every composite integer greater than 1 can be expressed as a product of primes, and this factorization is unique apart from the order of prime factors. Used to test whether exponential numbers like 6^n can end with 0.',
        '[{"title": "Prime Factorization", "problem": "Express 140 as a product of primes.", "steps": ["140 = 2 x 70", "70 = 2 x 35", "35 = 5 x 7"], "solution": "140 = 2^2 x 5 x 7", "concept_tag": "prime_factorization"}]'::jsonb,
        '[{"kind": "theorem", "label": "Fundamental Theorem of Arithmetic", "expression": "n = p1^a1 x p2^a2 x ... x pk^ak", "notes": "Unique prime factorization for composite integer n > 1."}]'::jsonb,
        '• Composite > 1 = unique product of primes.\n• Trailing zero requires both prime factors 2 and 5.', 'active', TRUE
    ),
    (
        '30000000-0000-0000-0000-000000000001', 2, 'HCF and LCM',
        'HCF uses smallest powers of common primes; LCM uses greatest powers of all primes involved.',
        'HCF is the product of smallest powers of common prime factors; LCM is the product of greatest powers of all prime factors involved.',
        '[{"title": "HCF & LCM Verification", "problem": "Find HCF and LCM of 26 and 91.", "steps": ["26 = 2 x 13", "91 = 7 x 13", "HCF = 13, LCM = 2 x 7 x 13 = 182"], "solution": "HCF = 13, LCM = 182; 13 x 182 = 26 x 91 = 2366", "concept_tag": "hcf_lcm_identity"}]'::jsonb,
        '[{"kind": "formula", "label": "Two-Number Identity", "expression": "HCF(a, b) x LCM(a, b) = a x b", "notes": "Applies to two positive integers only."}]'::jsonb,
        '• HCF = min common prime powers; LCM = max all prime powers.\n• Product rule applies to two positive integers only.', 'active', TRUE
    ),
    (
        '30000000-0000-0000-0000-000000000001', 3, 'Irrational Numbers',
        'Numbers like sqrt(2) cannot be written as p/q with integers p and q != 0.',
        'If prime p divides a^2, then p divides a. Assuming sqrt(p) = a/b in lowest terms yields a contradiction because p divides both a and b.',
        '[{"title": "Irrationality of sqrt(2)", "problem": "Prove sqrt(2) is irrational.", "steps": ["Assume sqrt(2) = a/b (coprime)", "a^2 = 2b^2 so 2 divides a", "Write a = 2c -> b^2 = 2c^2 so 2 divides b", "Contradicts coprime assumption"], "solution": "sqrt(2) is irrational.", "concept_tag": "irrational_proof"}]'::jsonb,
        '[{"kind": "theorem", "label": "Prime Divisibility Lemma", "expression": "If prime p | a^2, then p | a", "notes": "Core theorem for irrationality proofs."}]'::jsonb,
        '• Proof by contradiction using coprime integers a and b.\n• For compound forms like 3 + 2sqrt(5), isolate the radical.', 'active', TRUE
    ),
    (
        '30000000-0000-0000-0000-000000000001', 4, 'Euclid''s Division Lemma (Optional Enrichment)',
        'Optional enrichment: dividing positive integer a by b gives quotient q and remainder r.',
        'Retained as optional enrichment outside the rationalized CBSE core syllabus: a = bq + r with 0 <= r < b.',
        '[{"title": "Euclid Algorithm", "problem": "Find HCF(135, 225).", "steps": ["225 = 135(1) + 90", "135 = 90(1) + 45", "90 = 45(2) + 0"], "solution": "HCF = 45", "concept_tag": "euclid_enrichment"}]'::jsonb,
        '[{"kind": "theorem", "label": "Euclid''s Division Lemma (Enrichment)", "expression": "a = bq + r, 0 <= r < b", "notes": "Optional enrichment only."}]'::jsonb,
        '• Optional enrichment only (not in core CBSE board syllabus).', 'enrichment', TRUE
    ),
    (
        '30000000-0000-0000-0000-000000000002', 1, 'Chemical Equations',
        'Symbolic shorthand showing reactants turning into products.',
        'Chemical reactions show state, colour, gas, or temperature changes and are written as reactants -> products with physical states (s), (l), (g), (aq).',
        '[{"title": "Magnesium Combustion", "problem": "Write equation for burning Mg in air.", "steps": ["Magnesium + Oxygen -> Magnesium oxide", "Replace names with symbols: Mg + O2 -> MgO"], "solution": "Mg(s) + O2(g) -> MgO(s)", "concept_tag": "symbolic_equations"}]'::jsonb,
        '[{"kind": "rule", "label": "State Symbols", "expression": "(s) solid | (l) liquid | (g) gas | (aq) aqueous", "notes": "Written after each reactant and product."}]'::jsonb,
        '• Reactants on LHS, products on RHS.\n• Clean Mg ribbon before burning to remove MgO layer.', 'active', TRUE
    ),
    (
        '30000000-0000-0000-0000-000000000002', 2, 'Balancing Chemical Equations',
        'Equalizing atom counts of each element on both sides.',
        'By the Law of Conservation of Mass, total atoms of each element must be equal before and after reaction using stoichiometric coefficients only.',
        '[{"title": "Iron and Steam", "problem": "Balance Fe + H2O -> Fe3O4 + H2.", "steps": ["Balance O: Fe + 4H2O -> Fe3O4 + H2", "Balance H: Fe + 4H2O -> Fe3O4 + 4H2", "Balance Fe: 3Fe + 4H2O -> Fe3O4 + 4H2"], "solution": "3Fe(s) + 4H2O(g) -> Fe3O4(s) + 4H2(g)", "concept_tag": "balancing_equations"}]'::jsonb,
        '[{"kind": "theorem", "label": "Law of Conservation of Mass", "expression": "Atoms(LHS) = Atoms(RHS) for each element", "notes": "Never alter chemical subscripts."}]'::jsonb,
        '• Adjust coefficients only; never alter subscripts.\n• Start with the compound having maximum atoms.', 'active', TRUE
    ),
    (
        '30000000-0000-0000-0000-000000000002', 3, 'Types of Chemical Reactions',
        'Combination, decomposition, displacement, double displacement, exothermic, and endothermic reactions.',
        'Reactions are classified by bond rearrangement (combination, decomposition, displacement, double displacement/precipitation) and heat exchange.',
        '[{"title": "Displacement Reaction", "problem": "Fe(s) + CuSO4(aq) -> ?", "steps": ["Fe is more reactive than Cu", "Fe displaces Cu from CuSO4"], "solution": "FeSO4(aq) + Cu(s) (pale green solution + brown Cu deposit)", "concept_tag": "displacement_reaction"}]'::jsonb,
        '[{"kind": "formula", "label": "Reaction Patterns", "expression": "Comb: A+B->AB | Decomp: AB->A+B | Disp: A+BC->AC+B", "notes": "Precipitation forms an insoluble salt."}]'::jsonb,
        '• Thermal, electrolytic, and photolytic decomposition.\n• Respiration and quicklime slaking are exothermic.', 'active', TRUE
    ),
    (
        '30000000-0000-0000-0000-000000000002', 4, 'Oxidation and Reduction',
        'Oxidation gains oxygen/loses hydrogen; reduction loses oxygen/gains hydrogen.',
        'Redox reactions pair oxidation and reduction simultaneously; everyday effects include corrosion and rancidity.',
        '[{"title": "Redox Identification", "problem": "Analyze CuO + H2 -> Cu + H2O.", "steps": ["CuO loses O -> reduced (Oxidizing agent)", "H2 gains O -> oxidized (Reducing agent)"], "solution": "H2 oxidized, CuO reduced.", "concept_tag": "redox_analysis"}]'::jsonb,
        '[{"kind": "rule", "label": "Agents Rule", "expression": "Oxidizing agent gets reduced; Reducing agent gets oxidized", "notes": "Identify agents from LHS reactants."}]'::jsonb,
        '• Name oxidized/reduced species and agents from LHS.\n• Prevent rancidity with nitrogen flushing or antioxidants.', 'active', TRUE
    )
ON CONFLICT (chapter_id, order_index) DO NOTHING;
