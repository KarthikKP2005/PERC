-- ==============================================================================
-- PERC Migration 0007: Topic Doubt Clearance (Student -> Teacher Q&A)
-- Preserves full RLS isolation and PostgreSQL role grants.
-- ==============================================================================

CREATE TABLE IF NOT EXISTS public.topic_doubts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES public.student_profiles(id) ON DELETE CASCADE,
    subject_id UUID NOT NULL REFERENCES public.subjects(id) ON DELETE CASCADE,
    chapter_id UUID NOT NULL REFERENCES public.chapters(id) ON DELETE CASCADE,
    concept_id UUID NOT NULL REFERENCES public.concepts(id) ON DELETE CASCADE,
    doubt_text TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'answered')),
    teacher_answer TEXT,
    answered_by_teacher_id UUID REFERENCES public.teacher_profiles(id) ON DELETE SET NULL,
    answered_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_topic_doubts_student ON public.topic_doubts(student_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_topic_doubts_concept ON public.topic_doubts(concept_id, status);
CREATE INDEX IF NOT EXISTS idx_topic_doubts_status ON public.topic_doubts(status, created_at DESC);

DROP TRIGGER IF EXISTS trg_topic_doubts_updated_at ON public.topic_doubts;
CREATE TRIGGER trg_topic_doubts_updated_at
    BEFORE UPDATE ON public.topic_doubts
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.topic_doubts ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS doubts_admin_all ON public.topic_doubts;
CREATE POLICY doubts_admin_all ON public.topic_doubts
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

DROP POLICY IF EXISTS doubts_student_read_own ON public.topic_doubts;
CREATE POLICY doubts_student_read_own ON public.topic_doubts
    FOR SELECT USING (public.is_student_owner(student_id));

DROP POLICY IF EXISTS doubts_student_insert_own ON public.topic_doubts;
CREATE POLICY doubts_student_insert_own ON public.topic_doubts
    FOR INSERT WITH CHECK (
        public.is_student_owner(student_id)
        AND public.is_student_enrolled_in_subject(subject_id)
    );

DROP POLICY IF EXISTS doubts_teacher_read_assigned ON public.topic_doubts;
CREATE POLICY doubts_teacher_read_assigned ON public.topic_doubts
    FOR SELECT USING (public.is_teacher_of_student(student_id));

DROP POLICY IF EXISTS doubts_teacher_answer_assigned ON public.topic_doubts;
CREATE POLICY doubts_teacher_answer_assigned ON public.topic_doubts
    FOR UPDATE USING (public.is_teacher_of_student(student_id))
    WITH CHECK (public.is_teacher_of_student(student_id));

DROP POLICY IF EXISTS doubts_parent_read_linked ON public.topic_doubts;
CREATE POLICY doubts_parent_read_linked ON public.topic_doubts
    FOR SELECT USING (public.is_parent_of_student(student_id));

GRANT SELECT, INSERT, UPDATE, DELETE ON public.topic_doubts TO authenticated;
GRANT ALL PRIVILEGES ON public.topic_doubts TO service_role;
