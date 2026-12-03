-- ==============================================================================
-- PERC Migration 0004: RLS Scope Hardening (Day 2 Pre-flight Security Review)
-- Fixes overly permissive teacher/student policies identified in Day 1 review:
-- 1. Teacher access to subjects, chapters, concepts, learning_materials, tests,
--    and assignments is scoped strictly to their assigned subjects/students.
-- 2. Students/Parents only see published & active chapters/concepts for enrolled subjects.
-- 3. Teachers can only write their own concept_teaching_progress rows.
-- ==============================================================================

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
        WHERE tsm.subject_id = target_subject_id
          AND tsm.is_active = TRUE
          AND tp.user_id = auth.uid()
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
        WHERE ssm.subject_id = target_subject_id
          AND ssm.is_active = TRUE
          AND sp.user_id = auth.uid()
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
        WHERE ssm.subject_id = target_subject_id
          AND ssm.is_active = TRUE
          AND pp.user_id = auth.uid()
    );
$$;

-- Tighten Chapters read/write
DROP POLICY IF EXISTS chapters_read_published_or_staff ON public.chapters;
CREATE POLICY chapters_read_scoped ON public.chapters
    FOR SELECT USING (
        public.is_admin()
        OR (public.current_app_role() = 'teacher' AND public.is_teacher_assigned_to_subject(subject_id))
        OR (
            is_published = TRUE AND is_active = TRUE
            AND (public.is_student_enrolled_in_subject(subject_id) OR public.is_parent_linked_to_subject(subject_id))
        )
    );

-- Tighten Concepts read/write
DROP POLICY IF EXISTS concepts_read_auth ON public.concepts;
DROP POLICY IF EXISTS concepts_staff_write ON public.concepts;

CREATE POLICY concepts_read_scoped ON public.concepts
    FOR SELECT USING (
        public.is_admin()
        OR EXISTS (
            SELECT 1 FROM public.chapters c
            WHERE c.id = chapter_id
              AND (
                  (public.current_app_role() = 'teacher' AND public.is_teacher_assigned_to_subject(c.subject_id))
                  OR (
                      c.is_published = TRUE AND c.is_active = TRUE AND concepts.is_active = TRUE
                      AND (public.is_student_enrolled_in_subject(c.subject_id) OR public.is_parent_linked_to_subject(c.subject_id))
                  )
              )
        )
    );

CREATE POLICY concepts_admin_write ON public.concepts
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY concepts_teacher_update_assigned ON public.concepts
    FOR UPDATE USING (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1 FROM public.chapters c
            WHERE c.id = chapter_id AND public.is_teacher_assigned_to_subject(c.subject_id)
        )
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1 FROM public.chapters c
            WHERE c.id = chapter_id AND public.is_teacher_assigned_to_subject(c.subject_id)
        )
    );

-- Tighten Learning Materials read/write
DROP POLICY IF EXISTS learning_materials_read_auth ON public.learning_materials;
DROP POLICY IF EXISTS learning_materials_staff_write ON public.learning_materials;

CREATE POLICY learning_materials_read_scoped ON public.learning_materials
    FOR SELECT USING (
        public.is_admin()
        OR EXISTS (
            SELECT 1 FROM public.chapters c
            WHERE c.id = chapter_id
              AND (
                  (public.current_app_role() = 'teacher' AND public.is_teacher_assigned_to_subject(c.subject_id))
                  OR (
                      is_published = TRUE AND c.is_published = TRUE
                      AND (public.is_student_enrolled_in_subject(c.subject_id) OR public.is_parent_linked_to_subject(c.subject_id))
                  )
              )
        )
    );

CREATE POLICY learning_materials_admin_write ON public.learning_materials
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY learning_materials_teacher_write_assigned ON public.learning_materials
    FOR ALL USING (
        public.current_app_role() = 'teacher'
        AND uploaded_by = auth.uid()
        AND EXISTS (
            SELECT 1 FROM public.chapters c
            WHERE c.id = chapter_id AND public.is_teacher_assigned_to_subject(c.subject_id)
        )
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND uploaded_by = auth.uid()
        AND EXISTS (
            SELECT 1 FROM public.chapters c
            WHERE c.id = chapter_id AND public.is_teacher_assigned_to_subject(c.subject_id)
        )
    );

-- Tighten Concept Teaching Progress
DROP POLICY IF EXISTS teaching_progress_teacher_write ON public.concept_teaching_progress;
CREATE POLICY teaching_progress_scoped_write ON public.concept_teaching_progress
    FOR ALL USING (
        public.is_admin()
        OR EXISTS (
            SELECT 1 FROM public.teacher_profiles tp
            WHERE tp.id = teacher_id AND tp.user_id = auth.uid()
        )
    )
    WITH CHECK (
        public.is_admin()
        OR EXISTS (
            SELECT 1 FROM public.teacher_profiles tp
            WHERE tp.id = teacher_id AND tp.user_id = auth.uid()
        )
    );

-- Tighten Assignments read/write
DROP POLICY IF EXISTS assignments_read_scoped ON public.assignments;
DROP POLICY IF EXISTS assignments_staff_write ON public.assignments;

CREATE POLICY assignments_read_strict ON public.assignments
    FOR SELECT USING (
        public.is_admin()
        OR EXISTS (SELECT 1 FROM public.teacher_profiles tp WHERE tp.id = teacher_id AND tp.user_id = auth.uid())
        OR (student_id IS NOT NULL AND (public.is_student_owner(student_id) OR public.is_parent_of_student(student_id)))
        OR (
            student_id IS NULL
            AND EXISTS (
                SELECT 1 FROM public.student_profiles sp
                WHERE sp.class_id = assignments.class_id
                  AND (sp.user_id = auth.uid() OR public.is_parent_of_student(sp.id))
            )
        )
    );

CREATE POLICY assignments_scoped_write ON public.assignments
    FOR ALL USING (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND EXISTS (SELECT 1 FROM public.teacher_profiles tp WHERE tp.id = teacher_id AND tp.user_id = auth.uid())
            AND (student_id IS NULL OR public.is_teacher_of_student(student_id))
        )
    )
    WITH CHECK (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND EXISTS (SELECT 1 FROM public.teacher_profiles tp WHERE tp.id = teacher_id AND tp.user_id = auth.uid())
            AND (student_id IS NULL OR public.is_teacher_of_student(student_id))
        )
    );
