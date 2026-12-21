-- ==============================================================================
-- PERC Migration 0012: Chapter Mastery, 80% Passing Threshold & Progression Gate
-- Additive, backward-compatible migration preserving historical assessments and
-- conservatively initializing Chapter 1 unlocked per enrolled subject.
-- ==============================================================================

-- 1. Extend tests, test_questions & test_attempts for chapter mastery tracking
ALTER TABLE public.tests
    ADD COLUMN IF NOT EXISTS is_chapter_mastery BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS passing_threshold_pct NUMERIC(5, 2) NOT NULL DEFAULT 80.0;

DO $$
DECLARE
    c_name TEXT;
BEGIN
    FOR c_name IN
        SELECT conname
        FROM pg_constraint
        WHERE conrelid = 'public.tests'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid) LIKE '%test_type%'
    LOOP
        EXECUTE format('ALTER TABLE public.tests DROP CONSTRAINT IF EXISTS %I', c_name);
    END LOOP;
END $$;

ALTER TABLE public.tests
    ADD CONSTRAINT chk_tests_test_type
    CHECK (test_type IN ('weekly', 'practice', 'diagnostic', 'chapter_mastery'));

ALTER TABLE public.tests
    DROP CONSTRAINT IF EXISTS chk_tests_passing_threshold;
ALTER TABLE public.tests
    ADD CONSTRAINT chk_tests_passing_threshold
    CHECK (passing_threshold_pct > 0 AND passing_threshold_pct <= 100);

ALTER TABLE public.test_questions
    ADD COLUMN IF NOT EXISTS question_role TEXT NOT NULL DEFAULT 'current_chapter';

ALTER TABLE public.test_questions
    DROP CONSTRAINT IF EXISTS chk_test_questions_role;
ALTER TABLE public.test_questions
    ADD CONSTRAINT chk_test_questions_role
    CHECK (question_role IN ('current_chapter', 'revision'));

DO $$
DECLARE
    c_name TEXT;
BEGIN
    FOR c_name IN
        SELECT conname
        FROM pg_constraint
        WHERE conrelid = 'public.test_attempts'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid) LIKE '%attempt_mode%'
    LOOP
        EXECUTE format('ALTER TABLE public.test_attempts DROP CONSTRAINT IF EXISTS %I', c_name);
    END LOOP;
END $$;

ALTER TABLE public.test_attempts
    ADD CONSTRAINT chk_test_attempts_mode
    CHECK (attempt_mode IN ('weekly_test', 'practice', 'chapter_mastery'));

ALTER TABLE public.test_attempts
    ADD COLUMN IF NOT EXISTS chapter_id UUID REFERENCES public.chapters(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS chapter_mastery_pct NUMERIC(5, 2),
    ADD COLUMN IF NOT EXISTS chapter_passed BOOLEAN,
    ADD COLUMN IF NOT EXISTS revision_score NUMERIC(8, 2) NOT NULL DEFAULT 0.0,
    ADD COLUMN IF NOT EXISTS revision_max_score NUMERIC(8, 2) NOT NULL DEFAULT 0.0;

-- 2. Per-attempt question snapshot (supports unseen retake selection & Phase 16 revision split)
CREATE TABLE IF NOT EXISTS public.test_attempt_questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    attempt_id UUID NOT NULL REFERENCES public.test_attempts(id) ON DELETE CASCADE,
    question_id UUID NOT NULL REFERENCES public.questions(id) ON DELETE RESTRICT,
    order_index INTEGER NOT NULL CHECK (order_index > 0),
    marks NUMERIC(6, 2) NOT NULL DEFAULT 1.0 CHECK (marks > 0),
    question_role TEXT NOT NULL DEFAULT 'current_chapter' CHECK (question_role IN ('current_chapter', 'revision')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (attempt_id, question_id)
);

CREATE INDEX IF NOT EXISTS idx_test_attempt_questions_attempt
    ON public.test_attempt_questions(attempt_id, order_index);

-- 3. Student Chapter Mastery & Progression Gate Table
CREATE TABLE IF NOT EXISTS public.student_chapter_mastery (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES public.student_profiles(id) ON DELETE CASCADE,
    subject_id UUID NOT NULL REFERENCES public.subjects(id) ON DELETE CASCADE,
    chapter_id UUID NOT NULL REFERENCES public.chapters(id) ON DELETE CASCADE,
    best_mastery_pct NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    latest_mastery_pct NUMERIC(5, 2),
    total_attempts INTEGER NOT NULL DEFAULT 0,
    is_passed BOOLEAN NOT NULL DEFAULT FALSE,
    is_unlocked BOOLEAN NOT NULL DEFAULT FALSE,
    first_unlocked_at TIMESTAMPTZ,
    passed_at TIMESTAMPTZ,
    last_attempted_at TIMESTAMPTZ,
    latest_attempt_id UUID REFERENCES public.test_attempts(id) ON DELETE SET NULL,
    passed_attempt_id UUID REFERENCES public.test_attempts(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (student_id, chapter_id)
);

CREATE INDEX IF NOT EXISTS idx_student_chapter_mastery_student_subj
    ON public.student_chapter_mastery(student_id, subject_id);
CREATE INDEX IF NOT EXISTS idx_student_chapter_mastery_chapter_passed
    ON public.student_chapter_mastery(chapter_id, is_passed);
CREATE INDEX IF NOT EXISTS idx_test_attempts_student_chapter
    ON public.test_attempts(student_id, chapter_id, status);

DROP TRIGGER IF EXISTS trg_student_chapter_mastery_updated_at ON public.student_chapter_mastery;
CREATE TRIGGER trg_student_chapter_mastery_updated_at
    BEFORE UPDATE ON public.student_chapter_mastery
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 4. Conservative initial backfill for existing enrolled students:
-- Unlock ONLY the lowest-numbered published active chapter per enrolled subject.
INSERT INTO public.student_chapter_mastery (
    student_id,
    subject_id,
    chapter_id,
    best_mastery_pct,
    total_attempts,
    is_passed,
    is_unlocked,
    first_unlocked_at
)
SELECT
    ranked.student_id,
    ranked.subject_id,
    ranked.chapter_id,
    0.0,
    0,
    FALSE,
    (ranked.rn = 1),
    CASE WHEN ranked.rn = 1 THEN NOW() ELSE NULL END
FROM (
    SELECT
        ssm.student_id,
        ch.subject_id,
        ch.id AS chapter_id,
        ROW_NUMBER() OVER (
            PARTITION BY ssm.student_id, ch.subject_id
            ORDER BY ch.chapter_number ASC
        ) AS rn
    FROM public.student_subject_mapping ssm
    JOIN public.subjects subj ON subj.id = ssm.subject_id
    JOIN public.chapters ch ON ch.subject_id = ssm.subject_id
    WHERE ssm.is_active = TRUE
      AND subj.is_active = TRUE
      AND ch.is_published = TRUE
      AND ch.is_active = TRUE
) AS ranked
ON CONFLICT (student_id, chapter_id) DO NOTHING;

-- 5. RLS & Least-Privilege Grants (read-only for authenticated clients; mutations via trusted backend)
ALTER TABLE public.student_chapter_mastery ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.test_attempt_questions ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS scm_read_scoped ON public.student_chapter_mastery;
CREATE POLICY scm_read_scoped ON public.student_chapter_mastery
    FOR SELECT USING (
        public.is_admin()
        OR public.is_student_owner(student_id)
        OR public.is_teacher_of_student(student_id)
        OR public.is_parent_of_student(student_id)
    );

DROP POLICY IF EXISTS taq_read_scoped ON public.test_attempt_questions;
CREATE POLICY taq_read_scoped ON public.test_attempt_questions
    FOR SELECT USING (
        public.is_admin()
        OR public.current_app_role() = 'teacher'
        OR EXISTS (
            SELECT 1 FROM public.test_attempts ta
            WHERE ta.id = attempt_id AND public.is_student_owner(ta.student_id)
        )
    );

REVOKE ALL ON public.student_chapter_mastery FROM PUBLIC;
GRANT SELECT ON public.student_chapter_mastery TO authenticated;
GRANT ALL PRIVILEGES ON public.student_chapter_mastery TO service_role;

REVOKE ALL ON public.test_attempt_questions FROM PUBLIC;
GRANT SELECT ON public.test_attempt_questions TO authenticated;
GRANT ALL PRIVILEGES ON public.test_attempt_questions TO service_role;
