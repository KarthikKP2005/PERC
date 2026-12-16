-- ==============================================================================
-- PERC Seed 0003: CBSE Class 10 Question Bank (Mathematics & Science)
-- Idempotent SQL seed matching CBSE Class 10 Real Numbers & Chemical Reactions.
-- ==============================================================================

DO $$
DECLARE
    v_concept_id UUID;
    v_question_id UUID;
BEGIN
    -- Helper pattern: insert question + options if prompt does not already exist under concept
    -- 1. Math Concept 1: Fundamental Theorem of Arithmetic (MCQ Easy)
    SELECT id INTO v_concept_id FROM public.concepts
    WHERE chapter_id = '30000000-0000-0000-0000-000000000001' AND order_index = 1;
    IF v_concept_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM public.questions WHERE concept_id = v_concept_id AND prompt = 'What is the prime factorization of 140?'
    ) THEN
        INSERT INTO public.questions (concept_id, question_type, difficulty, prompt, explanation, marks)
        VALUES (v_concept_id, 'mcq', 'easy', 'What is the prime factorization of 140?', '140 = 2^2 x 5 x 7.', 1.0)
        RETURNING id INTO v_question_id;

        INSERT INTO public.question_options (question_id, option_label, option_text, is_correct, order_index) VALUES
            (v_question_id, 'A', '2^2 x 5 x 7', TRUE, 1),
            (v_question_id, 'B', '2 x 5^2 x 7', FALSE, 2),
            (v_question_id, 'C', '2^2 x 3 x 7', FALSE, 3),
            (v_question_id, 'D', '2 x 3 x 5 x 7', FALSE, 4);
    END IF;

    -- 2. Math Concept 2: HCF and LCM (Numerical Medium)
    SELECT id INTO v_concept_id FROM public.concepts
    WHERE chapter_id = '30000000-0000-0000-0000-000000000001' AND order_index = 2;
    IF v_concept_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM public.questions WHERE concept_id = v_concept_id AND prompt = 'Given that HCF(306, 657) = 9, find LCM(306, 657).'
    ) THEN
        INSERT INTO public.questions (concept_id, question_type, difficulty, prompt, correct_answer, numeric_tolerance, explanation, marks)
        VALUES (v_concept_id, 'numerical', 'medium', 'Given that HCF(306, 657) = 9, find LCM(306, 657).', '{"value": 22338}'::jsonb, 0.0, 'LCM = (306 x 657) / 9 = 22338.', 2.0);
    END IF;

    -- 3. Science Concept 2: Balancing Chemical Equations (Numerical Medium)
    SELECT id INTO v_concept_id FROM public.concepts
    WHERE chapter_id = '30000000-0000-0000-0000-000000000002' AND order_index = 2;
    IF v_concept_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM public.questions WHERE concept_id = v_concept_id AND prompt = 'In the balanced equation 3Fe + y*H2O -> Fe3O4 + 4H2, what is the stoichiometric coefficient y?'
    ) THEN
        INSERT INTO public.questions (concept_id, question_type, difficulty, prompt, correct_answer, numeric_tolerance, explanation, marks)
        VALUES (v_concept_id, 'numerical', 'medium', 'In the balanced equation 3Fe + y*H2O -> Fe3O4 + 4H2, what is the stoichiometric coefficient y?', '{"value": 4}'::jsonb, 0.0, 'Fe3O4 has 4 O atoms, requiring 4 H2O on LHS.', 2.0);
    END IF;

    -- 4. Science Concept 4: Oxidation and Reduction (MCQ Medium)
    SELECT id INTO v_concept_id FROM public.concepts
    WHERE chapter_id = '30000000-0000-0000-0000-000000000002' AND order_index = 4;
    IF v_concept_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM public.questions WHERE concept_id = v_concept_id AND prompt = 'In CuO + H2 -> Cu + H2O, which substance acts as the oxidizing agent?'
    ) THEN
        INSERT INTO public.questions (concept_id, question_type, difficulty, prompt, explanation, marks)
        VALUES (v_concept_id, 'mcq', 'medium', 'In CuO + H2 -> Cu + H2O, which substance acts as the oxidizing agent?', 'CuO loses oxygen (is reduced) and supplies oxygen to H2.', 1.0)
        RETURNING id INTO v_question_id;

        INSERT INTO public.question_options (question_id, option_label, option_text, is_correct, order_index) VALUES
            (v_question_id, 'A', 'CuO', TRUE, 1),
            (v_question_id, 'B', 'H2', FALSE, 2),
            (v_question_id, 'C', 'Cu', FALSE, 3),
            (v_question_id, 'D', 'H2O', FALSE, 4);
    END IF;
END $$;
