-- ==============================================================================
-- PERC Migration 0002: Row Level Security (RLS) Policies & Helper Functions
-- Protects student/minor data at the PostgreSQL layer (defense-in-depth).
-- ==============================================================================

-- Helper: current authenticated user's role
CREATE OR REPLACE FUNCTION public.current_app_role()
RETURNS TEXT
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT role FROM public.users WHERE id = auth.uid() AND is_active = TRUE;
$$;

CREATE OR REPLACE FUNCTION public.is_admin()
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1 FROM public.users
        WHERE id = auth.uid() AND role = 'admin' AND is_active = TRUE
    );
$$;

CREATE OR REPLACE FUNCTION public.is_student_owner(target_student_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1 FROM public.student_profiles sp
        WHERE sp.id = target_student_id AND sp.user_id = auth.uid()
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
        WHERE tsm.student_id = target_student_id
          AND tsm.is_active = TRUE
          AND tp.user_id = auth.uid()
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
        WHERE spm.student_id = target_student_id
          AND pp.user_id = auth.uid()
    );
$$;

-- Enable RLS across all tables
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.classes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.student_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.teacher_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.parent_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.student_parent_mapping ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.subjects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.teacher_student_mapping ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.student_subject_mapping ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chapters ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.concepts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.concept_teaching_progress ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.learning_materials ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.question_options ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.assignments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.test_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.test_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.student_answers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.attendance ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.concept_performance ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.revision_schedule ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.teacher_feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.weekly_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.academic_calendar ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.teacher_interventions ENABLE ROW LEVEL SECURITY;

-- ------------------------------------------------------------------------------
-- Policies: Users & Profiles
-- ------------------------------------------------------------------------------
CREATE POLICY users_select_self_or_admin ON public.users
    FOR SELECT USING (id = auth.uid() OR public.is_admin());

CREATE POLICY users_admin_all ON public.users
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY student_profiles_read_authorized ON public.student_profiles
    FOR SELECT USING (
        user_id = auth.uid()
        OR public.is_admin()
        OR public.is_teacher_of_student(id)
        OR public.is_parent_of_student(id)
    );

CREATE POLICY student_profiles_admin_write ON public.student_profiles
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY teacher_profiles_read ON public.teacher_profiles
    FOR SELECT USING (auth.uid() IS NOT NULL);

CREATE POLICY teacher_profiles_admin_write ON public.teacher_profiles
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY parent_profiles_read ON public.parent_profiles
    FOR SELECT USING (user_id = auth.uid() OR public.is_admin());

CREATE POLICY parent_profiles_admin_write ON public.parent_profiles
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY mappings_admin_all ON public.student_parent_mapping
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY spm_parent_read ON public.student_parent_mapping
    FOR SELECT USING (
        EXISTS (SELECT 1 FROM public.parent_profiles pp WHERE pp.id = parent_id AND pp.user_id = auth.uid())
        OR public.is_student_owner(student_id)
    );

CREATE POLICY tsm_read_scoped ON public.teacher_student_mapping
    FOR SELECT USING (
        public.is_admin()
        OR EXISTS (SELECT 1 FROM public.teacher_profiles tp WHERE tp.id = teacher_id AND tp.user_id = auth.uid())
        OR public.is_student_owner(student_id)
    );

CREATE POLICY tsm_admin_write ON public.teacher_student_mapping
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY ssm_read_scoped ON public.student_subject_mapping
    FOR SELECT USING (
        public.is_admin()
        OR public.is_student_owner(student_id)
        OR public.is_teacher_of_student(student_id)
        OR public.is_parent_of_student(student_id)
    );

CREATE POLICY ssm_admin_write ON public.student_subject_mapping
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

-- ------------------------------------------------------------------------------
-- Policies: Curriculum & Learning Content
-- ------------------------------------------------------------------------------
CREATE POLICY classes_read_auth ON public.classes FOR SELECT USING (auth.uid() IS NOT NULL);
CREATE POLICY classes_admin_write ON public.classes FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY subjects_read_auth ON public.subjects FOR SELECT USING (auth.uid() IS NOT NULL);
CREATE POLICY subjects_admin_write ON public.subjects FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY chapters_read_published_or_staff ON public.chapters
    FOR SELECT USING (is_published = TRUE OR public.current_app_role() IN ('admin', 'teacher'));
CREATE POLICY chapters_staff_write ON public.chapters
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY concepts_read_auth ON public.concepts
    FOR SELECT USING (auth.uid() IS NOT NULL);
CREATE POLICY concepts_staff_write ON public.concepts
    FOR ALL USING (public.current_app_role() IN ('admin', 'teacher'))
    WITH CHECK (public.current_app_role() IN ('admin', 'teacher'));

CREATE POLICY learning_materials_read_auth ON public.learning_materials
    FOR SELECT USING (is_published = TRUE OR public.current_app_role() IN ('admin', 'teacher'));
CREATE POLICY learning_materials_staff_write ON public.learning_materials
    FOR ALL USING (public.current_app_role() IN ('admin', 'teacher'))
    WITH CHECK (public.current_app_role() IN ('admin', 'teacher'));

CREATE POLICY teaching_progress_read_auth ON public.concept_teaching_progress
    FOR SELECT USING (auth.uid() IS NOT NULL);
CREATE POLICY teaching_progress_teacher_write ON public.concept_teaching_progress
    FOR ALL USING (public.current_app_role() IN ('admin', 'teacher'))
    WITH CHECK (public.current_app_role() IN ('admin', 'teacher'));

-- ------------------------------------------------------------------------------
-- Policies: Assessments, Student Records, Analytics & Reports
-- ------------------------------------------------------------------------------
-- Note: Direct client reads of questions/question_options are restricted to staff;
-- students receive sanitized question payloads via FastAPI endpoints.
CREATE POLICY questions_staff_all ON public.questions
    FOR ALL USING (public.current_app_role() IN ('admin', 'teacher'))
    WITH CHECK (public.current_app_role() IN ('admin', 'teacher'));

CREATE POLICY question_options_staff_all ON public.question_options
    FOR ALL USING (public.current_app_role() IN ('admin', 'teacher'))
    WITH CHECK (public.current_app_role() IN ('admin', 'teacher'));

CREATE POLICY tests_read_auth ON public.tests
    FOR SELECT USING (status = 'published' OR public.current_app_role() IN ('admin', 'teacher'));
CREATE POLICY tests_staff_write ON public.tests
    FOR ALL USING (public.current_app_role() IN ('admin', 'teacher'))
    WITH CHECK (public.current_app_role() IN ('admin', 'teacher'));

CREATE POLICY test_questions_staff ON public.test_questions
    FOR ALL USING (public.current_app_role() IN ('admin', 'teacher'))
    WITH CHECK (public.current_app_role() IN ('admin', 'teacher'));

CREATE POLICY assignments_read_scoped ON public.assignments
    FOR SELECT USING (
        public.is_admin()
        OR (student_id IS NOT NULL AND (public.is_student_owner(student_id) OR public.is_teacher_of_student(student_id) OR public.is_parent_of_student(student_id)))
        OR public.current_app_role() IN ('admin', 'teacher')
    );
CREATE POLICY assignments_staff_write ON public.assignments
    FOR ALL USING (public.current_app_role() IN ('admin', 'teacher'))
    WITH CHECK (public.current_app_role() IN ('admin', 'teacher'));

CREATE POLICY test_attempts_read_scoped ON public.test_attempts
    FOR SELECT USING (
        public.is_admin()
        OR public.is_student_owner(student_id)
        OR public.is_teacher_of_student(student_id)
        OR public.is_parent_of_student(student_id)
    );
CREATE POLICY test_attempts_student_insert ON public.test_attempts
    FOR INSERT WITH CHECK (public.is_student_owner(student_id) OR public.is_admin());

CREATE POLICY student_answers_read_scoped ON public.student_answers
    FOR SELECT USING (
        public.is_admin()
        OR public.is_student_owner(student_id)
        OR public.is_teacher_of_student(student_id)
        OR public.is_parent_of_student(student_id)
    );

CREATE POLICY attendance_read_scoped ON public.attendance
    FOR SELECT USING (
        public.is_admin()
        OR public.is_student_owner(student_id)
        OR public.is_teacher_of_student(student_id)
        OR public.is_parent_of_student(student_id)
    );
CREATE POLICY attendance_teacher_write ON public.attendance
    FOR ALL USING (public.is_admin() OR public.is_teacher_of_student(student_id))
    WITH CHECK (public.is_admin() OR public.is_teacher_of_student(student_id));

CREATE POLICY concept_perf_read_scoped ON public.concept_performance
    FOR SELECT USING (
        public.is_admin()
        OR public.is_student_owner(student_id)
        OR public.is_teacher_of_student(student_id)
        OR public.is_parent_of_student(student_id)
    );

CREATE POLICY revision_schedule_read_scoped ON public.revision_schedule
    FOR SELECT USING (
        public.is_admin()
        OR public.is_student_owner(student_id)
        OR public.is_teacher_of_student(student_id)
        OR public.is_parent_of_student(student_id)
    );

CREATE POLICY notifications_owner ON public.notifications
    FOR ALL USING (recipient_user_id = auth.uid() OR public.is_admin())
    WITH CHECK (recipient_user_id = auth.uid() OR public.is_admin());

CREATE POLICY teacher_feedback_read_scoped ON public.teacher_feedback
    FOR SELECT USING (
        public.is_admin()
        OR public.is_student_owner(student_id)
        OR public.is_teacher_of_student(student_id)
        OR (requires_parent_visibility = TRUE AND public.is_parent_of_student(student_id))
    );
CREATE POLICY teacher_feedback_staff_write ON public.teacher_feedback
    FOR ALL USING (public.is_admin() OR public.is_teacher_of_student(student_id))
    WITH CHECK (public.is_admin() OR public.is_teacher_of_student(student_id));

CREATE POLICY weekly_reports_read_scoped ON public.weekly_reports
    FOR SELECT USING (
        public.is_admin()
        OR public.is_student_owner(student_id)
        OR public.is_teacher_of_student(student_id)
        OR public.is_parent_of_student(student_id)
    );

CREATE POLICY academic_calendar_read_auth ON public.academic_calendar
    FOR SELECT USING (auth.uid() IS NOT NULL);
CREATE POLICY academic_calendar_admin_write ON public.academic_calendar
    FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin());

CREATE POLICY interventions_staff ON public.teacher_interventions
    FOR ALL USING (public.is_admin() OR public.is_teacher_of_student(student_id))
    WITH CHECK (public.is_admin() OR public.is_teacher_of_student(student_id));
