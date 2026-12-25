-- ==============================================================================
-- PERC Migration 0016 (PREPARED — DO NOT APPLY WITHOUT EXPLICIT APPROVAL)
-- Remaining RLS, Function Privilege & Trigger Hygiene Hardening (Phase 29H)
--
-- DEPENDENCY: Requires migrations 0014 and 0015 to be applied first
-- (uses public.is_teacher_of_student_subject(UUID, UUID) from 0014 and
-- public.is_current_teacher_profile(UUID) from 0015).
--
-- Non-destructive, idempotent, transaction-safe SQL migration.
-- Resolves Phase 29G findings G-01 through G-08 without altering 0001-0015.
-- ==============================================================================

-- Precondition guard: fail fast if migrations 0014 or 0015 have not been applied
DO $$
BEGIN
    IF to_regprocedure('public.is_teacher_of_student_subject(uuid,uuid)') IS NULL THEN
        RAISE EXCEPTION 'Migration 0016 requires migration 0014 (public.is_teacher_of_student_subject) to be applied first.';
    END IF;
    IF to_regprocedure('public.is_current_teacher_profile(uuid)') IS NULL THEN
        RAISE EXCEPTION 'Migration 0016 requires migration 0015 (public.is_current_teacher_profile) to be applied first.';
    END IF;
END $$;

-- Helper: checks whether target teacher_profiles.id is actively mapped to the
-- current active student OR an active child of the current active parent.
-- SECURITY DEFINER prevents RLS recursion between teacher_profiles and
-- teacher_student_mapping.
CREATE OR REPLACE FUNCTION public.is_teacher_mapped_to_current_viewer(target_teacher_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.teacher_student_mapping tsm
        JOIN public.student_profiles sp ON sp.id = tsm.student_id
        JOIN public.users su ON su.id = sp.user_id
        WHERE tsm.teacher_id = target_teacher_id
          AND tsm.is_active = TRUE
          AND sp.user_id = auth.uid()
          AND su.is_active = TRUE
    )
    OR EXISTS (
        SELECT 1
        FROM public.teacher_student_mapping tsm
        JOIN public.student_parent_mapping spm ON spm.student_id = tsm.student_id
        JOIN public.parent_profiles pp ON pp.id = spm.parent_id
        JOIN public.users pu ON pu.id = pp.user_id
        WHERE tsm.teacher_id = target_teacher_id
          AND tsm.is_active = TRUE
          AND pp.user_id = auth.uid()
          AND pu.is_active = TRUE
    );
$$;

REVOKE EXECUTE ON FUNCTION public.is_teacher_mapped_to_current_viewer(UUID) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.is_teacher_mapped_to_current_viewer(UUID) TO authenticated, service_role;

-- ------------------------------------------------------------------------------
-- G-01: Classes — scope reads to active assigned/enrolled/linked active classes
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS classes_read_auth ON public.classes;
DROP POLICY IF EXISTS classes_read_scoped ON public.classes;
CREATE POLICY classes_read_scoped ON public.classes
    FOR SELECT USING (
        public.is_admin()
        OR (
            is_active = TRUE
            AND (
                (
                    public.current_app_role() = 'teacher'
                    AND EXISTS (
                        SELECT 1
                        FROM public.subjects s
                        WHERE s.class_id = classes.id
                          AND s.is_active = TRUE
                          AND public.is_teacher_assigned_to_subject(s.id)
                    )
                )
                OR (
                    public.current_app_role() = 'student'
                    AND EXISTS (
                        SELECT 1
                        FROM public.student_profiles sp
                        JOIN public.users u ON u.id = sp.user_id
                        WHERE sp.class_id = classes.id
                          AND sp.user_id = auth.uid()
                          AND u.is_active = TRUE
                    )
                )
                OR (
                    public.current_app_role() = 'parent'
                    AND EXISTS (
                        SELECT 1
                        FROM public.student_profiles sp
                        JOIN public.student_parent_mapping spm ON spm.student_id = sp.id
                        JOIN public.parent_profiles pp ON pp.id = spm.parent_id
                        JOIN public.users u ON u.id = pp.user_id
                        WHERE sp.class_id = classes.id
                          AND pp.user_id = auth.uid()
                          AND u.is_active = TRUE
                    )
                )
            )
        )
    );

-- ------------------------------------------------------------------------------
-- G-02: Academic Calendar — scope reads to active classes & assigned subjects
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS academic_calendar_read_auth ON public.academic_calendar;
DROP POLICY IF EXISTS academic_calendar_read_scoped ON public.academic_calendar;
CREATE POLICY academic_calendar_read_scoped ON public.academic_calendar
    FOR SELECT USING (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND EXISTS (
                SELECT 1 FROM public.classes c
                WHERE c.id = academic_calendar.class_id
                  AND c.is_active = TRUE
            )
            AND (
                (
                    academic_calendar.subject_id IS NOT NULL
                    AND public.is_teacher_assigned_to_subject(academic_calendar.subject_id)
                )
                OR (
                    academic_calendar.subject_id IS NULL
                    AND EXISTS (
                        SELECT 1 FROM public.subjects s
                        WHERE s.class_id = academic_calendar.class_id
                          AND s.is_active = TRUE
                          AND public.is_teacher_assigned_to_subject(s.id)
                    )
                )
            )
        )
        OR (
            public.current_app_role() = 'student'
            AND EXISTS (
                SELECT 1
                FROM public.student_profiles sp
                JOIN public.classes c ON c.id = sp.class_id
                WHERE sp.class_id = academic_calendar.class_id
                  AND sp.user_id = auth.uid()
                  AND c.is_active = TRUE
            )
        )
        OR (
            public.current_app_role() = 'parent'
            AND EXISTS (
                SELECT 1
                FROM public.student_profiles sp
                JOIN public.classes c ON c.id = sp.class_id
                WHERE sp.class_id = academic_calendar.class_id
                  AND public.is_parent_of_student(sp.id)
                  AND c.is_active = TRUE
            )
        )
    );

-- ------------------------------------------------------------------------------
-- G-03: Teacher Profiles — scope reads to Admin, own active teacher, or
-- actively mapped student/parent (uses SECURITY DEFINER helper to avoid recursion)
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS teacher_profiles_read ON public.teacher_profiles;
DROP POLICY IF EXISTS teacher_profiles_read_scoped ON public.teacher_profiles;
CREATE POLICY teacher_profiles_read_scoped ON public.teacher_profiles
    FOR SELECT USING (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND user_id = auth.uid()
        )
        OR (
            public.current_app_role() IN ('student', 'parent')
            AND public.is_teacher_mapped_to_current_viewer(id)
        )
    );

-- ------------------------------------------------------------------------------
-- G-04: Concept Teaching Progress — split FOR ALL write into Admin + attributed,
-- subject- & class-scoped Teacher INSERT/UPDATE/DELETE policies
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS teaching_progress_scoped_write ON public.concept_teaching_progress;
DROP POLICY IF EXISTS teaching_progress_admin_all ON public.concept_teaching_progress;
CREATE POLICY teaching_progress_admin_all ON public.concept_teaching_progress
    FOR ALL
    USING (public.is_admin())
    WITH CHECK (public.is_admin());

DROP POLICY IF EXISTS teaching_progress_teacher_insert ON public.concept_teaching_progress;
CREATE POLICY teaching_progress_teacher_insert ON public.concept_teaching_progress
    FOR INSERT WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND EXISTS (
            SELECT 1
            FROM public.concepts con
            JOIN public.chapters ch ON ch.id = con.chapter_id
            JOIN public.subjects s ON s.id = ch.subject_id
            WHERE con.id = concept_teaching_progress.concept_id
              AND con.is_active = TRUE
              AND ch.is_active = TRUE
              AND s.is_active = TRUE
              AND s.class_id = concept_teaching_progress.class_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    );

DROP POLICY IF EXISTS teaching_progress_teacher_update ON public.concept_teaching_progress;
CREATE POLICY teaching_progress_teacher_update ON public.concept_teaching_progress
    FOR UPDATE
    USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND EXISTS (
            SELECT 1
            FROM public.concepts con
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE con.id = concept_teaching_progress.concept_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND EXISTS (
            SELECT 1
            FROM public.concepts con
            JOIN public.chapters ch ON ch.id = con.chapter_id
            JOIN public.subjects s ON s.id = ch.subject_id
            WHERE con.id = concept_teaching_progress.concept_id
              AND con.is_active = TRUE
              AND ch.is_active = TRUE
              AND s.is_active = TRUE
              AND s.class_id = concept_teaching_progress.class_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    );

DROP POLICY IF EXISTS teaching_progress_teacher_delete ON public.concept_teaching_progress;
CREATE POLICY teaching_progress_teacher_delete ON public.concept_teaching_progress
    FOR DELETE USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND EXISTS (
            SELECT 1
            FROM public.concepts con
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE con.id = concept_teaching_progress.concept_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    );

-- ------------------------------------------------------------------------------
-- G-05: Learning Materials — require active chapter & active assigned subject
-- for teacher writes (preserves Admin & all 0014 Storage protections)
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS learning_materials_teacher_write_assigned ON public.learning_materials;
DROP POLICY IF EXISTS learning_materials_teacher_insert ON public.learning_materials;
CREATE POLICY learning_materials_teacher_insert ON public.learning_materials
    FOR INSERT WITH CHECK (
        public.current_app_role() = 'teacher'
        AND uploaded_by = auth.uid()
        AND EXISTS (
            SELECT 1
            FROM public.chapters c
            JOIN public.subjects s ON s.id = c.subject_id
            WHERE c.id = learning_materials.chapter_id
              AND c.is_active = TRUE
              AND s.is_active = TRUE
              AND public.is_teacher_assigned_to_subject(c.subject_id)
        )
    );

DROP POLICY IF EXISTS learning_materials_teacher_update ON public.learning_materials;
CREATE POLICY learning_materials_teacher_update ON public.learning_materials
    FOR UPDATE
    USING (
        public.current_app_role() = 'teacher'
        AND uploaded_by = auth.uid()
        AND EXISTS (
            SELECT 1
            FROM public.chapters c
            JOIN public.subjects s ON s.id = c.subject_id
            WHERE c.id = learning_materials.chapter_id
              AND c.is_active = TRUE
              AND s.is_active = TRUE
              AND public.is_teacher_assigned_to_subject(c.subject_id)
        )
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND uploaded_by = auth.uid()
        AND EXISTS (
            SELECT 1
            FROM public.chapters c
            JOIN public.subjects s ON s.id = c.subject_id
            WHERE c.id = learning_materials.chapter_id
              AND c.is_active = TRUE
              AND s.is_active = TRUE
              AND public.is_teacher_assigned_to_subject(c.subject_id)
        )
    );

DROP POLICY IF EXISTS learning_materials_teacher_delete ON public.learning_materials;
CREATE POLICY learning_materials_teacher_delete ON public.learning_materials
    FOR DELETE USING (
        public.current_app_role() = 'teacher'
        AND uploaded_by = auth.uid()
        AND EXISTS (
            SELECT 1
            FROM public.chapters c
            JOIN public.subjects s ON s.id = c.subject_id
            WHERE c.id = learning_materials.chapter_id
              AND c.is_active = TRUE
              AND s.is_active = TRUE
              AND public.is_teacher_assigned_to_subject(c.subject_id)
        )
    );

-- ------------------------------------------------------------------------------
-- G-06: Block inactive users from self-read profiles and mapping tables
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS users_select_self_or_admin ON public.users;
CREATE POLICY users_select_self_or_admin ON public.users
    FOR SELECT USING (
        public.is_admin()
        OR (
            id = auth.uid()
            AND public.current_app_role() IS NOT NULL
        )
    );

DROP POLICY IF EXISTS student_profiles_read_authorized ON public.student_profiles;
CREATE POLICY student_profiles_read_authorized ON public.student_profiles
    FOR SELECT USING (
        public.is_admin()
        OR (
            user_id = auth.uid()
            AND public.current_app_role() IS NOT NULL
        )
        OR public.is_teacher_of_student(id)
        OR public.is_parent_of_student(id)
    );

DROP POLICY IF EXISTS parent_profiles_read ON public.parent_profiles;
CREATE POLICY parent_profiles_read ON public.parent_profiles
    FOR SELECT USING (
        public.is_admin()
        OR (
            user_id = auth.uid()
            AND public.current_app_role() IS NOT NULL
        )
    );

DROP POLICY IF EXISTS tsm_read_scoped ON public.teacher_student_mapping;
CREATE POLICY tsm_read_scoped ON public.teacher_student_mapping
    FOR SELECT USING (
        public.is_admin()
        OR public.is_current_teacher_profile(teacher_id)
        OR public.is_student_owner(student_id)
    );

DROP POLICY IF EXISTS spm_parent_read ON public.student_parent_mapping;
CREATE POLICY spm_parent_read ON public.student_parent_mapping
    FOR SELECT USING (
        public.is_admin()
        OR (
            public.current_app_role() = 'parent'
            AND EXISTS (
                SELECT 1
                FROM public.parent_profiles pp
                WHERE pp.id = student_parent_mapping.parent_id
                  AND pp.user_id = auth.uid()
            )
        )
        OR public.is_student_owner(student_id)
    );

-- ------------------------------------------------------------------------------
-- G-08: Pin search_path on public.set_updated_at()
-- ------------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = public
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

-- ------------------------------------------------------------------------------
-- G-07: Revoke unnecessary EXECUTE from PUBLIC and anon on pre-0015 helpers/triggers
-- (Preserves authenticated, service_role, owner, and trigger execution.)
-- ------------------------------------------------------------------------------
REVOKE EXECUTE ON FUNCTION public.current_app_role() FROM PUBLIC, anon;
REVOKE EXECUTE ON FUNCTION public.is_admin() FROM PUBLIC, anon;
REVOKE EXECUTE ON FUNCTION public.is_student_owner(UUID) FROM PUBLIC, anon;
REVOKE EXECUTE ON FUNCTION public.is_teacher_of_student(UUID) FROM PUBLIC, anon;
REVOKE EXECUTE ON FUNCTION public.is_parent_of_student(UUID) FROM PUBLIC, anon;
REVOKE EXECUTE ON FUNCTION public.is_teacher_assigned_to_subject(UUID) FROM PUBLIC, anon;
REVOKE EXECUTE ON FUNCTION public.is_student_enrolled_in_subject(UUID) FROM PUBLIC, anon;
REVOKE EXECUTE ON FUNCTION public.is_parent_linked_to_subject(UUID) FROM PUBLIC, anon;
REVOKE EXECUTE ON FUNCTION public.is_teacher_of_student_subject(UUID, UUID) FROM PUBLIC, anon;
REVOKE EXECUTE ON FUNCTION public.guard_topic_doubts_student_update() FROM PUBLIC, anon;
REVOKE EXECUTE ON FUNCTION public.guard_notifications_recipient_update() FROM PUBLIC, anon;
REVOKE EXECUTE ON FUNCTION public.set_updated_at() FROM PUBLIC, anon;

GRANT EXECUTE ON FUNCTION public.current_app_role() TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.is_admin() TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.is_student_owner(UUID) TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.is_teacher_of_student(UUID) TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.is_parent_of_student(UUID) TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.is_teacher_assigned_to_subject(UUID) TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.is_student_enrolled_in_subject(UUID) TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.is_parent_linked_to_subject(UUID) TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.is_teacher_of_student_subject(UUID, UUID) TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.guard_topic_doubts_student_update() TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.guard_notifications_recipient_update() TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.set_updated_at() TO authenticated, service_role;
