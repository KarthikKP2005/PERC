-- ==============================================================================
-- PERC Migration 0013: Student Question Exposure & Cumulative Revision Metadata
-- Additive, backward-compatible migration preserving historical assessments,
-- answers, and Phase 15 chapter mastery progression.
-- ==============================================================================

-- 1. Track whether a specific attempt snapshot question has already recorded exposure
ALTER TABLE public.test_attempt_questions
    ADD COLUMN IF NOT EXISTS exposure_recorded BOOLEAN NOT NULL DEFAULT FALSE;

-- Mark any already-submitted historical attempt snapshots as exposure_recorded = TRUE
-- so historical retries/reviews never retroactively inflate exposure metrics.
UPDATE public.test_attempt_questions taq
SET exposure_recorded = TRUE
FROM public.test_attempts ta
WHERE taq.attempt_id = ta.id
  AND ta.status <> 'in_progress'
  AND taq.exposure_recorded = FALSE;

-- 2. Per-student, per-question exposure & mistake tracking
CREATE TABLE IF NOT EXISTS public.student_question_exposure (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES public.student_profiles(id) ON DELETE CASCADE,
    question_id UUID NOT NULL REFERENCES public.questions(id) ON DELETE CASCADE,
    chapter_id UUID REFERENCES public.chapters(id) ON DELETE SET NULL,
    concept_id UUID REFERENCES public.concepts(id) ON DELETE SET NULL,
    exposure_count INTEGER NOT NULL DEFAULT 0 CHECK (exposure_count >= 0),
    last_exposed_at TIMESTAMPTZ,
    last_answered_at TIMESTAMPTZ,
    last_is_correct BOOLEAN,
    total_correct_attempts INTEGER NOT NULL DEFAULT 0 CHECK (total_correct_attempts >= 0),
    total_incorrect_attempts INTEGER NOT NULL DEFAULT 0 CHECK (total_incorrect_attempts >= 0),
    last_exposure_context TEXT NOT NULL DEFAULT 'practice'
        CHECK (last_exposure_context IN ('practice', 'chapter_assessment', 'weekly_test')),
    last_attempt_id UUID REFERENCES public.test_attempts(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (student_id, question_id)
);

CREATE INDEX IF NOT EXISTS idx_sqe_student_chapter
    ON public.student_question_exposure(student_id, chapter_id, exposure_count, last_exposed_at);
CREATE INDEX IF NOT EXISTS idx_sqe_student_concept
    ON public.student_question_exposure(student_id, concept_id, last_is_correct);
CREATE INDEX IF NOT EXISTS idx_sqe_last_attempt
    ON public.student_question_exposure(last_attempt_id);

DROP TRIGGER IF EXISTS trg_student_question_exposure_updated_at ON public.student_question_exposure;
CREATE TRIGGER trg_student_question_exposure_updated_at
    BEFORE UPDATE ON public.student_question_exposure
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 3. Strict Read-Only RLS for authenticated users (updates via trusted backend workflows)
ALTER TABLE public.student_question_exposure ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS sqe_read_scoped ON public.student_question_exposure;
CREATE POLICY sqe_read_scoped ON public.student_question_exposure
    FOR SELECT USING (
        public.is_admin()
        OR public.is_student_owner(student_id)
        OR public.is_teacher_of_student(student_id)
        OR public.is_parent_of_student(student_id)
    );

REVOKE ALL ON public.student_question_exposure FROM PUBLIC;
GRANT SELECT ON public.student_question_exposure TO authenticated;
GRANT ALL PRIVILEGES ON public.student_question_exposure TO service_role;
