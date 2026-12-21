-- ==============================================================================
-- PERC Migration 0010: Student Education Board Support & Archive Filtering Indexes
-- Additive, backward-compatible migration preserving all RLS policies, FKs, and grants.
-- ==============================================================================

ALTER TABLE public.student_profiles
    ADD COLUMN IF NOT EXISTS education_board TEXT,
    ADD COLUMN IF NOT EXISTS other_board_name TEXT;

-- Backfill existing students cleanly from their linked class board where possible
UPDATE public.student_profiles sp
SET
    education_board = CASE
        WHEN UPPER(TRIM(c.board)) = 'CBSE' THEN 'CBSE'
        WHEN UPPER(TRIM(c.board)) = 'ICSE' THEN 'ICSE'
        WHEN UPPER(REPLACE(TRIM(c.board), ' ', '_')) IN ('STATE_BOARD', 'STATEBOARD') THEN 'STATE_BOARD'
        ELSE 'OTHER'
    END,
    other_board_name = CASE
        WHEN UPPER(TRIM(c.board)) IN ('CBSE', 'ICSE')
          OR UPPER(REPLACE(TRIM(c.board), ' ', '_')) IN ('STATE_BOARD', 'STATEBOARD')
        THEN NULL
        ELSE COALESCE(NULLIF(TRIM(c.board), ''), 'Custom Board')
    END
FROM public.classes c
WHERE sp.class_id = c.id
  AND sp.education_board IS NULL;

UPDATE public.student_profiles
SET education_board = 'CBSE',
    other_board_name = NULL
WHERE education_board IS NULL;

ALTER TABLE public.student_profiles
    ALTER COLUMN education_board SET DEFAULT 'CBSE',
    ALTER COLUMN education_board SET NOT NULL;

ALTER TABLE public.student_profiles
    DROP CONSTRAINT IF EXISTS chk_student_education_board;
ALTER TABLE public.student_profiles
    ADD CONSTRAINT chk_student_education_board
    CHECK (education_board IN ('CBSE', 'ICSE', 'STATE_BOARD', 'OTHER'));

ALTER TABLE public.student_profiles
    DROP CONSTRAINT IF EXISTS chk_student_other_board_name;
ALTER TABLE public.student_profiles
    ADD CONSTRAINT chk_student_other_board_name
    CHECK (
        (education_board = 'OTHER' AND other_board_name IS NOT NULL AND length(btrim(other_board_name)) >= 2)
        OR (education_board <> 'OTHER' AND other_board_name IS NULL)
    );

CREATE INDEX IF NOT EXISTS idx_student_profiles_education_board
    ON public.student_profiles(education_board);
CREATE INDEX IF NOT EXISTS idx_subjects_class_active
    ON public.subjects(class_id, is_active);
CREATE INDEX IF NOT EXISTS idx_questions_concept_active
    ON public.questions(concept_id, is_active);
