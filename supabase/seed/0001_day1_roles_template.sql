-- ==============================================================================
-- PERC Seed 0001: Day 1 Base Academic Structure & Role Profile Template
-- Replace the placeholder UUIDs with actual auth.users(id) values created in
-- Supabase Auth (Authentication -> Users) for your 4 test accounts.
-- ==============================================================================

INSERT INTO public.classes (id, name, board, academic_year, is_active)
VALUES ('10000000-0000-0000-0000-000000000010', 'Class 10', 'CBSE', '2026-2027', TRUE)
ON CONFLICT (name, board, academic_year) DO NOTHING;

INSERT INTO public.subjects (id, class_id, name, code, description, is_active)
VALUES
    ('20000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000010', 'Mathematics', 'MATH-10', 'CBSE Class 10 Mathematics', TRUE),
    ('20000000-0000-0000-0000-000000000002', '10000000-0000-0000-0000-000000000010', 'Science', 'SCI-10', 'CBSE Class 10 Science', TRUE)
ON CONFLICT (class_id, code) DO NOTHING;

-- Example binding block (uncomment & replace UUIDs from Supabase Auth):
/*
INSERT INTO public.users (id, email, full_name, role) VALUES
    ('00000000-0000-0000-0000-000000000001', 'admin@perc.edu', 'Platform Admin', 'admin'),
    ('00000000-0000-0000-0000-000000000002', 'teacher@perc.edu', 'Ananya Sharma', 'teacher'),
    ('00000000-0000-0000-0000-000000000003', 'student@perc.edu', 'Aarav Verma', 'student'),
    ('00000000-0000-0000-0000-000000000004', 'parent@perc.edu', 'Rajesh Verma', 'parent')
ON CONFLICT (id) DO NOTHING;
*/
