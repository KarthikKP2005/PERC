-- ==============================================================================
-- PERC Migration 0014 (PREPARED — DO NOT APPLY WITHOUT EXPLICIT APPROVAL)
-- Security, RLS, Storage, & Role Grant Hardening (Phase 17 Release Audit)
-- Non-destructive, idempotent SQL migration preserving all historical data.
-- ==============================================================================

-- 1. Enforce active public.users(is_active = TRUE) & active subjects inside RLS helpers
CREATE OR REPLACE FUNCTION public.is_student_owner(target_student_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.student_profiles sp
        JOIN public.users u ON u.id = sp.user_id
        WHERE sp.id = target_student_id
          AND sp.user_id = auth.uid()
          AND u.is_active = TRUE
    );
$$;

CREATE OR REPLACE FUNCTION public.is_teacher_of_student(target_student_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.teacher_student_mapping tsm
        JOIN public.teacher_profiles tp ON tp.id = tsm.teacher_id
        JOIN public.users u ON u.id = tp.user_id
        WHERE tsm.student_id = target_student_id
          AND tsm.is_active = TRUE
          AND tp.user_id = auth.uid()
          AND u.is_active = TRUE
    );
$$;

CREATE OR REPLACE FUNCTION public.is_parent_of_student(target_student_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.student_parent_mapping spm
        JOIN public.parent_profiles pp ON pp.id = spm.parent_id
        JOIN public.users u ON u.id = pp.user_id
        WHERE spm.student_id = target_student_id
          AND pp.user_id = auth.uid()
          AND u.is_active = TRUE
    );
$$;

CREATE OR REPLACE FUNCTION public.is_teacher_assigned_to_subject(target_subject_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.teacher_student_mapping tsm
        JOIN public.teacher_profiles tp ON tp.id = tsm.teacher_id
        JOIN public.users u ON u.id = tp.user_id
        JOIN public.subjects s ON s.id = tsm.subject_id
        WHERE tsm.subject_id = target_subject_id
          AND tsm.is_active = TRUE
          AND tp.user_id = auth.uid()
          AND u.is_active = TRUE
          AND s.is_active = TRUE
    );
$$;

CREATE OR REPLACE FUNCTION public.is_student_enrolled_in_subject(target_subject_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.student_subject_mapping ssm
        JOIN public.student_profiles sp ON sp.id = ssm.student_id
        JOIN public.users u ON u.id = sp.user_id
        JOIN public.subjects s ON s.id = ssm.subject_id
        WHERE ssm.subject_id = target_subject_id
          AND ssm.is_active = TRUE
          AND sp.user_id = auth.uid()
          AND u.is_active = TRUE
          AND s.is_active = TRUE
    );
$$;

CREATE OR REPLACE FUNCTION public.is_parent_linked_to_subject(target_subject_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.student_subject_mapping ssm
        JOIN public.student_parent_mapping spm ON spm.student_id = ssm.student_id
        JOIN public.parent_profiles pp ON pp.id = spm.parent_id
        JOIN public.users u ON u.id = pp.user_id
        JOIN public.subjects s ON s.id = ssm.subject_id
        WHERE ssm.subject_id = target_subject_id
          AND ssm.is_active = TRUE
          AND pp.user_id = auth.uid()
          AND u.is_active = TRUE
          AND s.is_active = TRUE
    );
$$;

CREATE OR REPLACE FUNCTION public.is_teacher_of_student_subject(target_student_id UUID, target_subject_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.teacher_student_mapping tsm
        JOIN public.teacher_profiles tp ON tp.id = tsm.teacher_id
        JOIN public.users u ON u.id = tp.user_id
        WHERE tsm.student_id = target_student_id
          AND tsm.subject_id = target_subject_id
          AND tsm.is_active = TRUE
          AND tp.user_id = auth.uid()
          AND u.is_active = TRUE
    );
$$;

-- 2. Prevent forged evaluated / chapter_passed / scored test_attempts via direct PostgREST INSERT
DROP POLICY IF EXISTS test_attempts_student_insert ON public.test_attempts;
CREATE POLICY test_attempts_student_insert ON public.test_attempts
    FOR INSERT WITH CHECK (
        public.is_admin()
        OR (
            public.current_app_role() = 'student'
            AND public.is_student_owner(student_id)
            AND status = 'in_progress'
            AND total_score = 0
            AND max_score = 0
            AND accuracy_pct = 0
            AND revision_score = 0
            AND revision_max_score = 0
            AND chapter_mastery_pct IS NULL
            AND chapter_passed IS NULL
            AND submitted_at IS NULL
            AND (
                chapter_id IS NULL
                OR EXISTS (
                    SELECT 1 FROM public.chapters ch
                    WHERE ch.id = test_attempts.chapter_id
                      AND ch.is_published = TRUE
                      AND ch.is_active = TRUE
                      AND public.is_student_enrolled_in_subject(ch.subject_id)
                )
            )
            AND (
                test_id IS NULL
                OR EXISTS (
                    SELECT 1 FROM public.tests t
                    WHERE t.id = test_attempts.test_id
                      AND t.status = 'published'
                      AND public.is_student_enrolled_in_subject(t.subject_id)
                      AND (
                          test_attempts.chapter_id IS NULL
                          OR t.chapter_id IS NULL
                          OR t.chapter_id = test_attempts.chapter_id
                      )
                )
            )
        )
    );

-- 3. Prevent students from directly inserting/forging assistant/system AI messages or token_usage
DROP POLICY IF EXISTS ai_messages_student_own ON public.ai_doubt_messages;
DROP POLICY IF EXISTS ai_messages_student_read ON public.ai_doubt_messages;
CREATE POLICY ai_messages_student_read ON public.ai_doubt_messages
    FOR SELECT USING (
        public.is_admin()
        OR EXISTS (
            SELECT 1 FROM public.ai_doubt_sessions s
            WHERE s.id = session_id AND public.is_student_owner(s.student_id)
        )
    );

-- 4. Harden topic_doubts & topic_doubt_messages (subject scoping, active-only trigger guard, resolved checks)
DROP POLICY IF EXISTS doubts_student_insert_own ON public.topic_doubts;
CREATE POLICY doubts_student_insert_own ON public.topic_doubts
    FOR INSERT WITH CHECK (
        public.current_app_role() = 'student'
        AND public.is_student_owner(student_id)
        AND public.is_student_enrolled_in_subject(subject_id)
        AND status = 'open'
        AND teacher_answer IS NULL
        AND answered_by_teacher_id IS NULL
        AND answered_at IS NULL
        AND resolved_at IS NULL
        AND resolved_by_user_id IS NULL
        AND expired_at IS NULL
        AND origin_type = 'direct'
        AND assigned_teacher_id IS NULL
        AND escalated_at IS NULL
        AND student_read_at IS NULL
        AND (
            ai_session_id IS NULL
            OR EXISTS (
                SELECT 1 FROM public.ai_doubt_sessions s
                WHERE s.id = ai_session_id AND s.student_id = topic_doubts.student_id
            )
        )
        AND EXISTS (
            SELECT 1
            FROM public.concepts con
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE con.id = topic_doubts.concept_id
              AND ch.id = topic_doubts.chapter_id
              AND ch.subject_id = topic_doubts.subject_id
              AND ch.is_published = TRUE
              AND ch.is_active = TRUE
              AND con.is_active = TRUE
              AND con.syllabus_status <> 'archived'
        )
    );

DROP POLICY IF EXISTS doubts_teacher_read_assigned ON public.topic_doubts;
CREATE POLICY doubts_teacher_read_assigned ON public.topic_doubts
    FOR SELECT USING (
        public.current_app_role() = 'teacher'
        AND public.is_teacher_of_student_subject(student_id, subject_id)
    );

DROP POLICY IF EXISTS doubts_teacher_answer_assigned ON public.topic_doubts;
CREATE POLICY doubts_teacher_answer_assigned ON public.topic_doubts
    FOR UPDATE USING (
        public.current_app_role() = 'teacher'
        AND public.is_teacher_of_student_subject(student_id, subject_id)
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_teacher_of_student_subject(student_id, subject_id)
    );

CREATE OR REPLACE FUNCTION public.guard_topic_doubts_student_update()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF auth.uid() IS NOT NULL
       AND NOT public.is_admin()
       AND NOT public.is_teacher_of_student_subject(OLD.student_id, OLD.subject_id) THEN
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
           OR NEW.expired_at IS DISTINCT FROM OLD.expired_at
           OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
            RAISE EXCEPTION 'Students may only mark their own doubts as read.';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

DROP POLICY IF EXISTS doubt_messages_teacher_read ON public.topic_doubt_messages;
CREATE POLICY doubt_messages_teacher_read ON public.topic_doubt_messages
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM public.topic_doubts td
            WHERE td.id = doubt_id
              AND public.current_app_role() = 'teacher'
              AND public.is_teacher_of_student_subject(td.student_id, td.subject_id)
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
            WHERE td.id = doubt_id
              AND public.is_student_owner(td.student_id)
              AND td.status <> 'resolved'
              AND td.expired_at IS NULL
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
            WHERE td.id = doubt_id
              AND public.is_teacher_of_student_subject(td.student_id, td.subject_id)
              AND td.status <> 'resolved'
              AND td.expired_at IS NULL
        )
    );

-- 5. Remove leftover wide-open policy on concept_teaching_progress & scope test_attempt_questions / learning_materials / notifications
DROP POLICY IF EXISTS teaching_progress_read_auth ON public.concept_teaching_progress;
DROP POLICY IF EXISTS teaching_progress_read_scoped ON public.concept_teaching_progress;
CREATE POLICY teaching_progress_read_scoped ON public.concept_teaching_progress
    FOR SELECT USING (
        public.is_admin()
        OR EXISTS (
            SELECT 1 FROM public.concepts con
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE con.id = concept_id
              AND (
                  (public.current_app_role() = 'teacher' AND public.is_teacher_assigned_to_subject(ch.subject_id))
                  OR (
                      ch.is_published = TRUE AND ch.is_active = TRUE
                      AND (
                          public.is_student_enrolled_in_subject(ch.subject_id)
                          OR public.is_parent_linked_to_subject(ch.subject_id)
                      )
                  )
              )
        )
    );

DROP POLICY IF EXISTS taq_read_scoped ON public.test_attempt_questions;
CREATE POLICY taq_read_scoped ON public.test_attempt_questions
    FOR SELECT USING (
        public.is_admin()
        OR EXISTS (
            SELECT 1 FROM public.test_attempts ta
            WHERE ta.id = attempt_id
              AND (
                  public.is_student_owner(ta.student_id)
                  OR public.is_teacher_of_student(ta.student_id)
                  OR public.is_parent_of_student(ta.student_id)
              )
        )
    );

DROP POLICY IF EXISTS learning_materials_read_scoped ON public.learning_materials;
CREATE POLICY learning_materials_read_scoped ON public.learning_materials
    FOR SELECT USING (
        public.is_admin()
        OR EXISTS (
            SELECT 1 FROM public.chapters c
            WHERE c.id = learning_materials.chapter_id
              AND (
                  (public.current_app_role() = 'teacher' AND public.is_teacher_assigned_to_subject(c.subject_id))
                  OR (
                      learning_materials.is_published = TRUE
                      AND c.is_published = TRUE
                      AND c.is_active = TRUE
                      AND (
                          public.is_student_enrolled_in_subject(c.subject_id)
                          OR public.is_parent_linked_to_subject(c.subject_id)
                      )
                  )
              )
        )
    );

DROP POLICY IF EXISTS notifications_owner ON public.notifications;
DROP POLICY IF EXISTS notifications_owner_select ON public.notifications;
CREATE POLICY notifications_owner_select ON public.notifications
    FOR SELECT USING (
        public.is_admin()
        OR (
            recipient_user_id = auth.uid()
            AND public.current_app_role() IS NOT NULL
        )
    );
DROP POLICY IF EXISTS notifications_owner_mark_read ON public.notifications;
CREATE POLICY notifications_owner_mark_read ON public.notifications
    FOR UPDATE USING (
        public.is_admin()
        OR (
            recipient_user_id = auth.uid()
            AND public.current_app_role() IS NOT NULL
        )
    )
    WITH CHECK (
        public.is_admin()
        OR (
            recipient_user_id = auth.uid()
            AND public.current_app_role() IS NOT NULL
        )
    );

-- Restrict direct authenticated notification updates to `is_read` only (triggers alphabetically before trg_notifications_updated_at)
CREATE OR REPLACE FUNCTION public.guard_notifications_recipient_update()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF auth.uid() IS NOT NULL AND NOT public.is_admin() THEN
        IF NEW.id IS DISTINCT FROM OLD.id
           OR NEW.recipient_user_id IS DISTINCT FROM OLD.recipient_user_id
           OR NEW.type IS DISTINCT FROM OLD.type
           OR NEW.title IS DISTINCT FROM OLD.title
           OR NEW.body IS DISTINCT FROM OLD.body
           OR NEW.payload IS DISTINCT FROM OLD.payload
           OR NEW.channel IS DISTINCT FROM OLD.channel
           OR NEW.sent_at IS DISTINCT FROM OLD.sent_at
           OR NEW.created_at IS DISTINCT FROM OLD.created_at
           OR NEW.updated_at IS DISTINCT FROM OLD.updated_at THEN
            RAISE EXCEPTION 'Recipients may only update notification read status.';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_guard_notifications_recipient_update ON public.notifications;
CREATE TRIGGER trg_guard_notifications_recipient_update
    BEFORE UPDATE ON public.notifications
    FOR EACH ROW EXECUTE FUNCTION public.guard_notifications_recipient_update();

-- 6. Scope Storage upload/update policies for teachers to active assigned subject chapters & index storage_path
CREATE INDEX IF NOT EXISTS idx_learning_materials_storage_path
    ON public.learning_materials(storage_path);

DROP POLICY IF EXISTS "Admins and Teachers can upload learning materials" ON storage.objects;
CREATE POLICY "Admins and Teachers can upload learning materials"
ON storage.objects FOR INSERT
WITH CHECK (
    bucket_id = 'learning-materials'
    AND (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND EXISTS (
                SELECT 1 FROM public.chapters c
                WHERE split_part(storage.objects.name, '/', 1) = c.id::text
                  AND c.is_active = TRUE
                  AND public.is_teacher_assigned_to_subject(c.subject_id)
            )
        )
    )
);

DROP POLICY IF EXISTS "Admins and Teachers can update learning materials" ON storage.objects;
CREATE POLICY "Admins and Teachers can update learning materials"
ON storage.objects FOR UPDATE
USING (
    bucket_id = 'learning-materials'
    AND (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND EXISTS (
                SELECT 1 FROM public.chapters c
                WHERE split_part(storage.objects.name, '/', 1) = c.id::text
                  AND c.is_active = TRUE
                  AND public.is_teacher_assigned_to_subject(c.subject_id)
            )
            AND (
                EXISTS (
                    SELECT 1 FROM public.learning_materials lm
                    WHERE lm.storage_path = storage.objects.name
                      AND lm.uploaded_by = auth.uid()
                )
                OR (
                    storage.objects.owner = auth.uid()
                    AND NOT EXISTS (
                        SELECT 1 FROM public.learning_materials lm
                        WHERE lm.storage_path = storage.objects.name
                    )
                )
            )
        )
    )
)
WITH CHECK (
    bucket_id = 'learning-materials'
    AND (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND EXISTS (
                SELECT 1 FROM public.chapters c
                WHERE split_part(storage.objects.name, '/', 1) = c.id::text
                  AND c.is_active = TRUE
                  AND public.is_teacher_assigned_to_subject(c.subject_id)
            )
            AND (
                EXISTS (
                    SELECT 1 FROM public.learning_materials lm
                    WHERE lm.storage_path = storage.objects.name
                      AND lm.uploaded_by = auth.uid()
                )
                OR (
                    storage.objects.owner = auth.uid()
                    AND NOT EXISTS (
                        SELECT 1 FROM public.learning_materials lm
                        WHERE lm.storage_path = storage.objects.name
                    )
                )
            )
        )
    )
);

-- 7. Tighten PostgreSQL table privileges & reset default privileges for future tables (postgres owner role)
REVOKE INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES, MAINTAIN ON ALL TABLES IN SCHEMA public FROM PUBLIC, anon;
REVOKE TRUNCATE, TRIGGER, REFERENCES, MAINTAIN ON ALL TABLES IN SCHEMA public FROM authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
    REVOKE SELECT, INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES, MAINTAIN ON TABLES FROM PUBLIC, anon, authenticated;

REVOKE INSERT, UPDATE, DELETE ON public.notifications FROM PUBLIC, anon;
REVOKE INSERT, DELETE ON public.notifications FROM authenticated;
GRANT SELECT, UPDATE ON public.notifications TO authenticated;

REVOKE INSERT, UPDATE, DELETE ON public.student_chapter_mastery FROM PUBLIC, anon, authenticated;
REVOKE INSERT, UPDATE, DELETE ON public.test_attempt_questions FROM PUBLIC, anon, authenticated;
REVOKE INSERT, UPDATE, DELETE ON public.student_question_exposure FROM PUBLIC, anon, authenticated;
REVOKE INSERT, UPDATE, DELETE ON public.ai_doubt_messages FROM PUBLIC, anon, authenticated;
REVOKE INSERT, UPDATE, DELETE ON public.student_answers FROM PUBLIC, anon, authenticated;
REVOKE INSERT, UPDATE, DELETE ON public.concept_performance FROM PUBLIC, anon, authenticated;
REVOKE INSERT, UPDATE, DELETE ON public.revision_schedule FROM PUBLIC, anon, authenticated;
REVOKE INSERT, UPDATE, DELETE ON public.weekly_reports FROM PUBLIC, anon, authenticated;
REVOKE INSERT, UPDATE, DELETE ON public.topic_doubt_messages FROM PUBLIC, anon;
REVOKE UPDATE, DELETE ON public.topic_doubt_messages FROM authenticated;

GRANT SELECT ON public.student_chapter_mastery TO authenticated;
GRANT SELECT ON public.test_attempt_questions TO authenticated;
GRANT SELECT ON public.student_question_exposure TO authenticated;
GRANT SELECT ON public.ai_doubt_messages TO authenticated;
GRANT SELECT ON public.student_answers TO authenticated;
GRANT SELECT ON public.concept_performance TO authenticated;
GRANT SELECT ON public.revision_schedule TO authenticated;
GRANT SELECT ON public.weekly_reports TO authenticated;
GRANT SELECT, INSERT ON public.topic_doubt_messages TO authenticated;
