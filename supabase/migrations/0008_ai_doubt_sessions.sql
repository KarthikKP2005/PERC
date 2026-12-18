-- ==============================================================================
-- PERC Migration 0008: AI Doubt Sessions & Messages (Gemini Integration)
-- Strict student ownership RLS + read-only Admin aggregate oversight.
-- No API keys or provider credentials are stored in the database.
-- ==============================================================================

CREATE TABLE IF NOT EXISTS public.ai_doubt_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES public.student_profiles(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    subject_id UUID NOT NULL REFERENCES public.subjects(id) ON DELETE CASCADE,
    chapter_id UUID REFERENCES public.chapters(id) ON DELETE SET NULL,
    concept_id UUID REFERENCES public.concepts(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.ai_doubt_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES public.ai_doubt_sessions(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('student', 'assistant', 'system')),
    message TEXT NOT NULL,
    model TEXT,
    token_usage JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL DEFAULT 'ok' CHECK (status IN ('ok', 'error')),
    error_category TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_sessions_student_updated
    ON public.ai_doubt_sessions(student_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_ai_sessions_subject_chapter
    ON public.ai_doubt_sessions(subject_id, chapter_id);
CREATE INDEX IF NOT EXISTS idx_ai_messages_session_created
    ON public.ai_doubt_messages(session_id, created_at ASC);
CREATE INDEX IF NOT EXISTS idx_ai_messages_status
    ON public.ai_doubt_messages(status, error_category);

DROP TRIGGER IF EXISTS trg_ai_doubt_sessions_updated_at ON public.ai_doubt_sessions;
CREATE TRIGGER trg_ai_doubt_sessions_updated_at
    BEFORE UPDATE ON public.ai_doubt_sessions
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.ai_doubt_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_doubt_messages ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS ai_sessions_student_own ON public.ai_doubt_sessions;
CREATE POLICY ai_sessions_student_own ON public.ai_doubt_sessions
    FOR ALL
    USING (public.is_student_owner(student_id))
    WITH CHECK (
        public.is_student_owner(student_id)
        AND public.is_student_enrolled_in_subject(subject_id)
    );

DROP POLICY IF EXISTS ai_sessions_admin_select ON public.ai_doubt_sessions;
CREATE POLICY ai_sessions_admin_select ON public.ai_doubt_sessions
    FOR SELECT USING (public.is_admin());

DROP POLICY IF EXISTS ai_messages_student_own ON public.ai_doubt_messages;
CREATE POLICY ai_messages_student_own ON public.ai_doubt_messages
    FOR ALL
    USING (
        EXISTS (
            SELECT 1 FROM public.ai_doubt_sessions s
            WHERE s.id = session_id AND public.is_student_owner(s.student_id)
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.ai_doubt_sessions s
            WHERE s.id = session_id AND public.is_student_owner(s.student_id)
        )
    );

DROP POLICY IF EXISTS ai_messages_admin_select ON public.ai_doubt_messages;
CREATE POLICY ai_messages_admin_select ON public.ai_doubt_messages
    FOR SELECT USING (public.is_admin());

GRANT SELECT, INSERT, UPDATE, DELETE ON public.ai_doubt_sessions, public.ai_doubt_messages TO authenticated;
GRANT ALL PRIVILEGES ON public.ai_doubt_sessions, public.ai_doubt_messages TO service_role;
