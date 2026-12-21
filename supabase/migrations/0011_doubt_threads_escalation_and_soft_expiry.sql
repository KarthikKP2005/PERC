-- ==============================================================================
-- PERC Migration 0011: Topic Doubt Threads, AI Escalation Tracking & Soft Expiry
-- Additive, backward-compatible migration preserving existing doubts, answers,
-- notifications, and RLS isolation while preventing destructive 3-hour deletion.
-- ==============================================================================

-- 1. Extend public.topic_doubts with assignment, AI escalation, resolution & soft expiry
ALTER TABLE public.topic_doubts
    ADD COLUMN IF NOT EXISTS assigned_teacher_id UUID REFERENCES public.teacher_profiles(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS origin_type TEXT NOT NULL DEFAULT 'direct',
    ADD COLUMN IF NOT EXISTS ai_session_id UUID REFERENCES public.ai_doubt_sessions(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS escalated_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS resolved_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS resolved_by_user_id UUID REFERENCES public.users(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS expired_at TIMESTAMPTZ;

-- Safely widen status check constraint from ('open', 'answered') to ('open', 'answered', 'resolved')
DO $$
DECLARE
    c_name TEXT;
BEGIN
    FOR c_name IN
        SELECT conname
        FROM pg_constraint
        WHERE conrelid = 'public.topic_doubts'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid) LIKE '%status%'
    LOOP
        EXECUTE format('ALTER TABLE public.topic_doubts DROP CONSTRAINT IF EXISTS %I', c_name);
    END LOOP;
END $$;

ALTER TABLE public.topic_doubts
    ADD CONSTRAINT chk_topic_doubts_status
    CHECK (status IN ('open', 'answered', 'resolved'));

ALTER TABLE public.topic_doubts
    DROP CONSTRAINT IF EXISTS chk_topic_doubts_origin_type;
ALTER TABLE public.topic_doubts
    ADD CONSTRAINT chk_topic_doubts_origin_type
    CHECK (origin_type IN ('direct', 'ai_escalation'));

-- Backfill assigned_teacher_id from answered_by_teacher_id where missing
UPDATE public.topic_doubts
SET assigned_teacher_id = answered_by_teacher_id
WHERE assigned_teacher_id IS NULL
  AND answered_by_teacher_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_topic_doubts_assigned_teacher
    ON public.topic_doubts(assigned_teacher_id, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_topic_doubts_origin_ai_session
    ON public.topic_doubts(origin_type, ai_session_id);
CREATE INDEX IF NOT EXISTS idx_topic_doubts_soft_expiry
    ON public.topic_doubts(expired_at, answered_at, student_read_at, resolved_at);

-- Update student column-guard trigger so new metadata columns remain immutable by students
CREATE OR REPLACE FUNCTION public.guard_topic_doubts_student_update()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF auth.uid() IS NOT NULL
       AND public.current_app_role() = 'student'
       AND NOT public.is_admin()
       AND NOT public.is_teacher_of_student(NEW.student_id) THEN
        IF NEW.student_id IS DISTINCT FROM OLD.student_id
           OR NEW.subject_id IS DISTINCT FROM OLD.subject_id
           OR NEW.chapter_id IS DISTINCT FROM OLD.chapter_id
           OR NEW.concept_id IS DISTINCT FROM OLD.concept_id
           OR NEW.doubt_text IS DISTINCT FROM OLD.doubt_text
           OR NEW.status IS DISTINCT FROM OLD.status
           OR NEW.teacher_answer IS DISTINCT FROM OLD.teacher_answer
           OR NEW.answered_by_teacher_id IS DISTINCT FROM OLD.answered_by_teacher_id
           OR NEW.answered_at IS DISTINCT FROM OLD.answered_at
           OR NEW.assigned_teacher_id IS DISTINCT FROM OLD.assigned_teacher_id
           OR NEW.origin_type IS DISTINCT FROM OLD.origin_type
           OR NEW.ai_session_id IS DISTINCT FROM OLD.ai_session_id
           OR NEW.escalated_at IS DISTINCT FROM OLD.escalated_at
           OR NEW.resolved_at IS DISTINCT FROM OLD.resolved_at
           OR NEW.resolved_by_user_id IS DISTINCT FROM OLD.resolved_by_user_id
           OR NEW.expired_at IS DISTINCT FROM OLD.expired_at THEN
            RAISE EXCEPTION 'Students may only mark their own doubts as read.';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

-- 2. Append-only conversation messages table (original doubt remains on public.topic_doubts)
CREATE TABLE IF NOT EXISTS public.topic_doubt_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    doubt_id UUID NOT NULL REFERENCES public.topic_doubts(id) ON DELETE CASCADE,
    sender_user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE RESTRICT,
    sender_role TEXT NOT NULL CHECK (sender_role IN ('student', 'teacher')),
    message_text TEXT NOT NULL CHECK (length(btrim(message_text)) >= 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_topic_doubt_messages_doubt_created
    ON public.topic_doubt_messages(doubt_id, created_at ASC);
CREATE INDEX IF NOT EXISTS idx_topic_doubt_messages_sender
    ON public.topic_doubt_messages(sender_user_id, created_at DESC);

-- Backfill any pre-existing answered doubts into topic_doubt_messages without duplicating if already backfilled
INSERT INTO public.topic_doubt_messages (doubt_id, sender_user_id, sender_role, message_text, created_at)
SELECT
    td.id,
    tp.user_id,
    'teacher',
    td.teacher_answer,
    COALESCE(td.answered_at, td.updated_at, td.created_at)
FROM public.topic_doubts td
JOIN public.teacher_profiles tp ON tp.id = td.answered_by_teacher_id
WHERE td.teacher_answer IS NOT NULL
  AND length(btrim(td.teacher_answer)) > 0
  AND NOT EXISTS (
      SELECT 1 FROM public.topic_doubt_messages m WHERE m.doubt_id = td.id
  );

-- 3. Strict RLS & Grants on topic_doubt_messages (Admin read-only; Student & Teacher role-verified)
ALTER TABLE public.topic_doubt_messages ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS doubt_messages_admin_read ON public.topic_doubt_messages;
CREATE POLICY doubt_messages_admin_read ON public.topic_doubt_messages
    FOR SELECT USING (public.is_admin());

DROP POLICY IF EXISTS doubt_messages_student_read ON public.topic_doubt_messages;
CREATE POLICY doubt_messages_student_read ON public.topic_doubt_messages
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM public.topic_doubts td
            WHERE td.id = doubt_id AND public.is_student_owner(td.student_id)
        )
    );

DROP POLICY IF EXISTS doubt_messages_teacher_read ON public.topic_doubt_messages;
CREATE POLICY doubt_messages_teacher_read ON public.topic_doubt_messages
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM public.topic_doubts td
            WHERE td.id = doubt_id AND public.is_teacher_of_student(td.student_id)
        )
    );

DROP POLICY IF EXISTS doubt_messages_student_insert ON public.topic_doubt_messages;
CREATE POLICY doubt_messages_student_insert ON public.topic_doubt_messages
    FOR INSERT WITH CHECK (
        sender_role = 'student'
        AND sender_user_id = auth.uid()
        AND public.current_app_role() = 'student'
        AND EXISTS (
            SELECT 1 FROM public.topic_doubts td
            WHERE td.id = doubt_id AND public.is_student_owner(td.student_id)
        )
    );

DROP POLICY IF EXISTS doubt_messages_teacher_insert ON public.topic_doubt_messages;
CREATE POLICY doubt_messages_teacher_insert ON public.topic_doubt_messages
    FOR INSERT WITH CHECK (
        sender_role = 'teacher'
        AND sender_user_id = auth.uid()
        AND public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1 FROM public.topic_doubts td
            WHERE td.id = doubt_id AND public.is_teacher_of_student(td.student_id)
        )
    );

REVOKE ALL ON public.topic_doubt_messages FROM PUBLIC;
GRANT SELECT, INSERT ON public.topic_doubt_messages TO authenticated;
GRANT ALL PRIVILEGES ON public.topic_doubt_messages TO service_role;
