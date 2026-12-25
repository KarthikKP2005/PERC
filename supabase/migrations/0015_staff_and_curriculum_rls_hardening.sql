-- ==============================================================================
-- PERC Migration 0015 (PREPARED — DO NOT APPLY WITHOUT EXPLICIT APPROVAL)
-- Staff, Assessment, Attribution & Curriculum RLS Hardening (Phase 29F)
--
-- DEPENDENCY: Requires migration 0014_security_and_rls_hardening.sql to be
-- applied first (uses public.is_teacher_of_student_subject(UUID, UUID) and
-- active-user / active-subject checks in RLS helper functions).
--
-- Non-destructive, idempotent, transaction-safe SQL migration.
-- Preserves all historical data, Admin access, and FastAPI backend flows.
-- ==============================================================================

-- Precondition guard: fail fast if migration 0014 has not been applied
DO $$
BEGIN
    IF to_regprocedure('public.is_teacher_of_student_subject(uuid,uuid)') IS NULL THEN
        RAISE EXCEPTION 'Migration 0015 requires migration 0014 (public.is_teacher_of_student_subject) to be applied first.';
    END IF;
END $$;

-- Helper: verifies target teacher_profiles.id belongs to the active authenticated user
-- Note: tests/attendance/teacher_feedback/teacher_interventions/assignments.teacher_id
-- reference public.teacher_profiles(id), NOT public.users(id) / auth.uid().
CREATE OR REPLACE FUNCTION public.is_current_teacher_profile(target_teacher_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.teacher_profiles tp
        JOIN public.users u ON u.id = tp.user_id
        WHERE tp.id = target_teacher_id
          AND tp.user_id = auth.uid()
          AND u.is_active = TRUE
    );
$$;

REVOKE EXECUTE ON FUNCTION public.is_current_teacher_profile(UUID) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.is_current_teacher_profile(UUID) TO authenticated, service_role;

-- ------------------------------------------------------------------------------
-- F-01: Tests — scope teacher read/write to own tests in assigned active subjects
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS tests_read_auth ON public.tests;
DROP POLICY IF EXISTS tests_read_scoped ON public.tests;
CREATE POLICY tests_read_scoped ON public.tests
    FOR SELECT USING (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND public.is_current_teacher_profile(teacher_id)
            AND public.is_teacher_assigned_to_subject(subject_id)
        )
        OR (
            status = 'published'
            AND (
                public.is_student_enrolled_in_subject(subject_id)
                OR public.is_parent_linked_to_subject(subject_id)
            )
        )
    );

DROP POLICY IF EXISTS tests_staff_write ON public.tests;
DROP POLICY IF EXISTS tests_admin_all ON public.tests;
CREATE POLICY tests_admin_all ON public.tests
    FOR ALL
    USING (public.is_admin())
    WITH CHECK (public.is_admin());

DROP POLICY IF EXISTS tests_teacher_insert ON public.tests;
CREATE POLICY tests_teacher_insert ON public.tests
    FOR INSERT WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_assigned_to_subject(subject_id)
        AND (
            chapter_id IS NULL
            OR EXISTS (
                SELECT 1 FROM public.chapters ch
                WHERE ch.id = tests.chapter_id
                  AND ch.subject_id = tests.subject_id
                  AND ch.is_active = TRUE
            )
        )
    );

DROP POLICY IF EXISTS tests_teacher_update ON public.tests;
CREATE POLICY tests_teacher_update ON public.tests
    FOR UPDATE
    USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_assigned_to_subject(subject_id)
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_assigned_to_subject(subject_id)
        AND (
            chapter_id IS NULL
            OR EXISTS (
                SELECT 1 FROM public.chapters ch
                WHERE ch.id = tests.chapter_id
                  AND ch.subject_id = tests.subject_id
                  AND ch.is_active = TRUE
            )
        )
    );

DROP POLICY IF EXISTS tests_teacher_delete ON public.tests;
CREATE POLICY tests_teacher_delete ON public.tests
    FOR DELETE USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_assigned_to_subject(subject_id)
    );

-- ------------------------------------------------------------------------------
-- F-02: Test Questions — scope teacher access to own tests & matching subject
-- (Students/Parents remain blocked; sanitized payloads come from FastAPI.)
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS test_questions_staff ON public.test_questions;
DROP POLICY IF EXISTS test_questions_admin_all ON public.test_questions;
CREATE POLICY test_questions_admin_all ON public.test_questions
    FOR ALL
    USING (public.is_admin())
    WITH CHECK (public.is_admin());

DROP POLICY IF EXISTS test_questions_teacher_select ON public.test_questions;
CREATE POLICY test_questions_teacher_select ON public.test_questions
    FOR SELECT USING (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1 FROM public.tests t
            WHERE t.id = test_questions.test_id
              AND public.is_current_teacher_profile(t.teacher_id)
              AND public.is_teacher_assigned_to_subject(t.subject_id)
        )
    );

DROP POLICY IF EXISTS test_questions_teacher_insert ON public.test_questions;
CREATE POLICY test_questions_teacher_insert ON public.test_questions
    FOR INSERT WITH CHECK (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.tests t
            JOIN public.questions q ON q.id = test_questions.question_id
            JOIN public.concepts con ON con.id = q.concept_id
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE t.id = test_questions.test_id
              AND public.is_current_teacher_profile(t.teacher_id)
              AND public.is_teacher_assigned_to_subject(t.subject_id)
              AND ch.subject_id = t.subject_id
        )
    );

DROP POLICY IF EXISTS test_questions_teacher_update ON public.test_questions;
CREATE POLICY test_questions_teacher_update ON public.test_questions
    FOR UPDATE
    USING (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1 FROM public.tests t
            WHERE t.id = test_questions.test_id
              AND public.is_current_teacher_profile(t.teacher_id)
              AND public.is_teacher_assigned_to_subject(t.subject_id)
        )
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.tests t
            JOIN public.questions q ON q.id = test_questions.question_id
            JOIN public.concepts con ON con.id = q.concept_id
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE t.id = test_questions.test_id
              AND public.is_current_teacher_profile(t.teacher_id)
              AND public.is_teacher_assigned_to_subject(t.subject_id)
              AND ch.subject_id = t.subject_id
        )
    );

DROP POLICY IF EXISTS test_questions_teacher_delete ON public.test_questions;
CREATE POLICY test_questions_teacher_delete ON public.test_questions
    FOR DELETE USING (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1 FROM public.tests t
            WHERE t.id = test_questions.test_id
              AND public.is_current_teacher_profile(t.teacher_id)
              AND public.is_teacher_assigned_to_subject(t.subject_id)
        )
    );

-- ------------------------------------------------------------------------------
-- F-03: Questions & Question Options — scope teacher access to assigned subjects
-- (Students/Parents remain completely blocked from answer keys.)
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS questions_staff_all ON public.questions;
DROP POLICY IF EXISTS questions_admin_all ON public.questions;
CREATE POLICY questions_admin_all ON public.questions
    FOR ALL
    USING (public.is_admin())
    WITH CHECK (public.is_admin());

DROP POLICY IF EXISTS questions_teacher_select ON public.questions;
CREATE POLICY questions_teacher_select ON public.questions
    FOR SELECT USING (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.concepts con
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE con.id = questions.concept_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    );

DROP POLICY IF EXISTS questions_teacher_insert ON public.questions;
CREATE POLICY questions_teacher_insert ON public.questions
    FOR INSERT WITH CHECK (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.concepts con
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE con.id = questions.concept_id
              AND ch.is_active = TRUE
              AND con.is_active = TRUE
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    );

DROP POLICY IF EXISTS questions_teacher_update ON public.questions;
CREATE POLICY questions_teacher_update ON public.questions
    FOR UPDATE
    USING (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.concepts con
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE con.id = questions.concept_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.concepts con
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE con.id = questions.concept_id
              AND ch.is_active = TRUE
              AND con.is_active = TRUE
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    );

DROP POLICY IF EXISTS questions_teacher_delete ON public.questions;
CREATE POLICY questions_teacher_delete ON public.questions
    FOR DELETE USING (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.concepts con
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE con.id = questions.concept_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    );

DROP POLICY IF EXISTS question_options_staff_all ON public.question_options;
DROP POLICY IF EXISTS question_options_admin_all ON public.question_options;
CREATE POLICY question_options_admin_all ON public.question_options
    FOR ALL
    USING (public.is_admin())
    WITH CHECK (public.is_admin());

DROP POLICY IF EXISTS question_options_teacher_select ON public.question_options;
CREATE POLICY question_options_teacher_select ON public.question_options
    FOR SELECT USING (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.questions q
            JOIN public.concepts con ON con.id = q.concept_id
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE q.id = question_options.question_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    );

DROP POLICY IF EXISTS question_options_teacher_insert ON public.question_options;
CREATE POLICY question_options_teacher_insert ON public.question_options
    FOR INSERT WITH CHECK (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.questions q
            JOIN public.concepts con ON con.id = q.concept_id
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE q.id = question_options.question_id
              AND ch.is_active = TRUE
              AND con.is_active = TRUE
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    );

DROP POLICY IF EXISTS question_options_teacher_update ON public.question_options;
CREATE POLICY question_options_teacher_update ON public.question_options
    FOR UPDATE
    USING (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.questions q
            JOIN public.concepts con ON con.id = q.concept_id
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE q.id = question_options.question_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.questions q
            JOIN public.concepts con ON con.id = q.concept_id
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE q.id = question_options.question_id
              AND ch.is_active = TRUE
              AND con.is_active = TRUE
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    );

DROP POLICY IF EXISTS question_options_teacher_delete ON public.question_options;
CREATE POLICY question_options_teacher_delete ON public.question_options
    FOR DELETE USING (
        public.current_app_role() = 'teacher'
        AND EXISTS (
            SELECT 1
            FROM public.questions q
            JOIN public.concepts con ON con.id = q.concept_id
            JOIN public.chapters ch ON ch.id = con.chapter_id
            WHERE q.id = question_options.question_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
        )
    );

-- ------------------------------------------------------------------------------
-- F-04: Attendance — enforce teacher attribution, subject scope & enrollment
-- (Read policy attendance_read_scoped remains intact with 0014 active checks.)
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS attendance_teacher_write ON public.attendance;
DROP POLICY IF EXISTS attendance_admin_all ON public.attendance;
CREATE POLICY attendance_admin_all ON public.attendance
    FOR ALL
    USING (public.is_admin())
    WITH CHECK (public.is_admin());

DROP POLICY IF EXISTS attendance_teacher_insert ON public.attendance;
CREATE POLICY attendance_teacher_insert ON public.attendance
    FOR INSERT WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND (
            (
                subject_id IS NOT NULL
                AND public.is_teacher_of_student_subject(student_id, subject_id)
                AND EXISTS (
                    SELECT 1
                    FROM public.student_subject_mapping ssm
                    JOIN public.subjects s ON s.id = ssm.subject_id
                    WHERE ssm.student_id = attendance.student_id
                      AND ssm.subject_id = attendance.subject_id
                      AND ssm.is_active = TRUE
                      AND s.is_active = TRUE
                )
            )
            OR (
                subject_id IS NULL
                AND EXISTS (
                    SELECT 1
                    FROM public.student_profiles sp
                    JOIN public.teacher_student_mapping tsm ON tsm.student_id = sp.id
                    JOIN public.subjects s ON s.id = tsm.subject_id
                    WHERE sp.id = attendance.student_id
                      AND sp.class_id IS NOT NULL
                      AND s.class_id = sp.class_id
                      AND s.is_active = TRUE
                      AND tsm.teacher_id = attendance.teacher_id
                      AND tsm.is_active = TRUE
                )
            )
        )
    );

DROP POLICY IF EXISTS attendance_teacher_update ON public.attendance;
CREATE POLICY attendance_teacher_update ON public.attendance
    FOR UPDATE
    USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND (
            (subject_id IS NOT NULL AND public.is_teacher_of_student_subject(student_id, subject_id))
            OR (subject_id IS NULL AND public.is_teacher_of_student(student_id))
        )
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND (
            (
                subject_id IS NOT NULL
                AND public.is_teacher_of_student_subject(student_id, subject_id)
                AND EXISTS (
                    SELECT 1
                    FROM public.student_subject_mapping ssm
                    JOIN public.subjects s ON s.id = ssm.subject_id
                    WHERE ssm.student_id = attendance.student_id
                      AND ssm.subject_id = attendance.subject_id
                      AND ssm.is_active = TRUE
                      AND s.is_active = TRUE
                )
            )
            OR (
                subject_id IS NULL
                AND EXISTS (
                    SELECT 1
                    FROM public.student_profiles sp
                    JOIN public.teacher_student_mapping tsm ON tsm.student_id = sp.id
                    JOIN public.subjects s ON s.id = tsm.subject_id
                    WHERE sp.id = attendance.student_id
                      AND sp.class_id IS NOT NULL
                      AND s.class_id = sp.class_id
                      AND s.is_active = TRUE
                      AND tsm.teacher_id = attendance.teacher_id
                      AND tsm.is_active = TRUE
                )
            )
        )
    );

DROP POLICY IF EXISTS attendance_teacher_delete ON public.attendance;
CREATE POLICY attendance_teacher_delete ON public.attendance
    FOR DELETE USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND (
            (subject_id IS NOT NULL AND public.is_teacher_of_student_subject(student_id, subject_id))
            OR (subject_id IS NULL AND public.is_teacher_of_student(student_id))
        )
    );

-- ------------------------------------------------------------------------------
-- F-05: Teacher Feedback & Interventions — enforce teacher attribution
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS teacher_feedback_staff_write ON public.teacher_feedback;
DROP POLICY IF EXISTS teacher_feedback_admin_all ON public.teacher_feedback;
CREATE POLICY teacher_feedback_admin_all ON public.teacher_feedback
    FOR ALL
    USING (public.is_admin())
    WITH CHECK (public.is_admin());

DROP POLICY IF EXISTS teacher_feedback_teacher_insert ON public.teacher_feedback;
CREATE POLICY teacher_feedback_teacher_insert ON public.teacher_feedback
    FOR INSERT WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_of_student(student_id)
        AND (
            concept_id IS NULL
            OR EXISTS (
                SELECT 1
                FROM public.concepts con
                JOIN public.chapters ch ON ch.id = con.chapter_id
                WHERE con.id = teacher_feedback.concept_id
                  AND public.is_teacher_of_student_subject(teacher_feedback.student_id, ch.subject_id)
            )
        )
        AND (
            test_attempt_id IS NULL
            OR EXISTS (
                SELECT 1 FROM public.test_attempts ta
                WHERE ta.id = teacher_feedback.test_attempt_id
                  AND ta.student_id = teacher_feedback.student_id
            )
        )
    );

DROP POLICY IF EXISTS teacher_feedback_teacher_update ON public.teacher_feedback;
CREATE POLICY teacher_feedback_teacher_update ON public.teacher_feedback
    FOR UPDATE
    USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_of_student(student_id)
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_of_student(student_id)
        AND (
            concept_id IS NULL
            OR EXISTS (
                SELECT 1
                FROM public.concepts con
                JOIN public.chapters ch ON ch.id = con.chapter_id
                WHERE con.id = teacher_feedback.concept_id
                  AND public.is_teacher_of_student_subject(teacher_feedback.student_id, ch.subject_id)
            )
        )
        AND (
            test_attempt_id IS NULL
            OR EXISTS (
                SELECT 1 FROM public.test_attempts ta
                WHERE ta.id = teacher_feedback.test_attempt_id
                  AND ta.student_id = teacher_feedback.student_id
            )
        )
    );

DROP POLICY IF EXISTS teacher_feedback_teacher_delete ON public.teacher_feedback;
CREATE POLICY teacher_feedback_teacher_delete ON public.teacher_feedback
    FOR DELETE USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_of_student(student_id)
    );

DROP POLICY IF EXISTS interventions_staff ON public.teacher_interventions;
DROP POLICY IF EXISTS interventions_admin_all ON public.teacher_interventions;
CREATE POLICY interventions_admin_all ON public.teacher_interventions
    FOR ALL
    USING (public.is_admin())
    WITH CHECK (public.is_admin());

DROP POLICY IF EXISTS interventions_teacher_select ON public.teacher_interventions;
CREATE POLICY interventions_teacher_select ON public.teacher_interventions
    FOR SELECT USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_of_student(student_id)
    );

DROP POLICY IF EXISTS interventions_teacher_insert ON public.teacher_interventions;
CREATE POLICY interventions_teacher_insert ON public.teacher_interventions
    FOR INSERT WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_of_student(student_id)
    );

DROP POLICY IF EXISTS interventions_teacher_update ON public.teacher_interventions;
CREATE POLICY interventions_teacher_update ON public.teacher_interventions
    FOR UPDATE
    USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_of_student(student_id)
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_of_student(student_id)
    );

DROP POLICY IF EXISTS interventions_teacher_delete ON public.teacher_interventions;
CREATE POLICY interventions_teacher_delete ON public.teacher_interventions
    FOR DELETE USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND public.is_teacher_of_student(student_id)
    );

-- ------------------------------------------------------------------------------
-- F-06: Assignments — enforce chapter/subject/class scope for class-wide &
-- student-specific writes, plus teacher attribution
-- (assignments_read_strict remains intact with 0014 active checks.)
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS assignments_scoped_write ON public.assignments;
DROP POLICY IF EXISTS assignments_admin_all ON public.assignments;
CREATE POLICY assignments_admin_all ON public.assignments
    FOR ALL
    USING (public.is_admin())
    WITH CHECK (public.is_admin());

DROP POLICY IF EXISTS assignments_teacher_insert ON public.assignments;
CREATE POLICY assignments_teacher_insert ON public.assignments
    FOR INSERT WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND EXISTS (
            SELECT 1
            FROM public.chapters ch
            JOIN public.subjects s ON s.id = ch.subject_id
            WHERE ch.id = assignments.chapter_id
              AND ch.is_active = TRUE
              AND s.is_active = TRUE
              AND s.class_id = assignments.class_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
              AND (
                  assignments.student_id IS NULL
                  OR (
                      public.is_teacher_of_student_subject(assignments.student_id, ch.subject_id)
                      AND EXISTS (
                          SELECT 1 FROM public.student_subject_mapping ssm
                          WHERE ssm.student_id = assignments.student_id
                            AND ssm.subject_id = ch.subject_id
                            AND ssm.is_active = TRUE
                      )
                  )
              )
        )
        AND (
            concept_id IS NULL
            OR EXISTS (
                SELECT 1 FROM public.concepts con
                WHERE con.id = assignments.concept_id
                  AND con.chapter_id = assignments.chapter_id
                  AND con.is_active = TRUE
            )
        )
    );

DROP POLICY IF EXISTS assignments_teacher_update ON public.assignments;
CREATE POLICY assignments_teacher_update ON public.assignments
    FOR UPDATE
    USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND EXISTS (
            SELECT 1
            FROM public.chapters ch
            WHERE ch.id = assignments.chapter_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
              AND (
                  assignments.student_id IS NULL
                  OR public.is_teacher_of_student_subject(assignments.student_id, ch.subject_id)
              )
        )
    )
    WITH CHECK (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND EXISTS (
            SELECT 1
            FROM public.chapters ch
            JOIN public.subjects s ON s.id = ch.subject_id
            WHERE ch.id = assignments.chapter_id
              AND ch.is_active = TRUE
              AND s.is_active = TRUE
              AND s.class_id = assignments.class_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
              AND (
                  assignments.student_id IS NULL
                  OR (
                      public.is_teacher_of_student_subject(assignments.student_id, ch.subject_id)
                      AND EXISTS (
                          SELECT 1 FROM public.student_subject_mapping ssm
                          WHERE ssm.student_id = assignments.student_id
                            AND ssm.subject_id = ch.subject_id
                            AND ssm.is_active = TRUE
                      )
                  )
              )
        )
        AND (
            concept_id IS NULL
            OR EXISTS (
                SELECT 1 FROM public.concepts con
                WHERE con.id = assignments.concept_id
                  AND con.chapter_id = assignments.chapter_id
                  AND con.is_active = TRUE
            )
        )
    );

DROP POLICY IF EXISTS assignments_teacher_delete ON public.assignments;
CREATE POLICY assignments_teacher_delete ON public.assignments
    FOR DELETE USING (
        public.current_app_role() = 'teacher'
        AND public.is_current_teacher_profile(teacher_id)
        AND EXISTS (
            SELECT 1
            FROM public.chapters ch
            WHERE ch.id = assignments.chapter_id
              AND public.is_teacher_assigned_to_subject(ch.subject_id)
              AND (
                  assignments.student_id IS NULL
                  OR public.is_teacher_of_student_subject(assignments.student_id, ch.subject_id)
              )
        )
    );

-- ------------------------------------------------------------------------------
-- F-07: Subjects — block inactive users & scope visibility to active assignments
-- (Admin retains full visibility including archived subjects.)
-- ------------------------------------------------------------------------------
DROP POLICY IF EXISTS subjects_read_auth ON public.subjects;
DROP POLICY IF EXISTS subjects_read_scoped ON public.subjects;
CREATE POLICY subjects_read_scoped ON public.subjects
    FOR SELECT USING (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND is_active = TRUE
            AND public.is_teacher_assigned_to_subject(id)
        )
        OR (
            is_active = TRUE
            AND (
                public.is_student_enrolled_in_subject(id)
                OR public.is_parent_linked_to_subject(id)
            )
        )
    );
