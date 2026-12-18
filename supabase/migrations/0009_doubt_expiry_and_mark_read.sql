-- ==============================================================================
-- PERC Migration 0009: 3-Hour Doubt Clearance Visibility & Student Read Tracking
-- Adds student_read_at to topic_doubts so doubts auto-expire 3 hours after
-- being answered by a teacher or marked read by the student.
-- ==============================================================================

ALTER TABLE public.topic_doubts
    ADD COLUMN IF NOT EXISTS student_read_at TIMESTAMPTZ;

CREATE INDEX IF NOT EXISTS idx_topic_doubts_expiry
    ON public.topic_doubts(answered_at, student_read_at);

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
           OR NEW.answered_at IS DISTINCT FROM OLD.answered_at THEN
            RAISE EXCEPTION 'Students may only mark their own doubts as read.';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_guard_topic_doubts_student_update ON public.topic_doubts;
CREATE TRIGGER trg_guard_topic_doubts_student_update
    BEFORE UPDATE ON public.topic_doubts
    FOR EACH ROW EXECUTE FUNCTION public.guard_topic_doubts_student_update();

DROP POLICY IF EXISTS doubts_student_mark_read ON public.topic_doubts;
CREATE POLICY doubts_student_mark_read ON public.topic_doubts
    FOR UPDATE USING (public.is_student_owner(student_id))
    WITH CHECK (public.is_student_owner(student_id));
