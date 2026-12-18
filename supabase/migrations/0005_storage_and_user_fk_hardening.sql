-- ==============================================================================
-- PERC Migration 0005: Storage RLS Hardening & 1:1 auth.users(id) Foreign Key
-- ==============================================================================

-- 1. Enforce 1:1 provisioning between public.users(id) and Supabase auth.users(id)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'fk_users_auth_users'
          AND conrelid = 'public.users'::regclass
    ) THEN
        ALTER TABLE public.users
            ADD CONSTRAINT fk_users_auth_users
            FOREIGN KEY (id) REFERENCES auth.users(id) ON DELETE CASCADE;
    END IF;
END $$;

-- 2. Tighten learning-materials Storage SELECT policy to match DB subject-level RLS
DROP POLICY IF EXISTS "Authenticated users can read learning materials" ON storage.objects;

CREATE POLICY "Scoped users can read authorized learning materials"
ON storage.objects FOR SELECT
USING (
    bucket_id = 'learning-materials'
    AND (
        public.is_admin()
        OR EXISTS (
            SELECT 1
            FROM public.learning_materials lm
            JOIN public.chapters c ON c.id = lm.chapter_id
            WHERE lm.storage_path = storage.objects.name
              AND (
                  (public.current_app_role() = 'teacher' AND public.is_teacher_assigned_to_subject(c.subject_id))
                  OR (
                      lm.is_published = TRUE
                      AND c.is_published = TRUE
                      AND c.is_active = TRUE
                      AND (
                          public.is_student_enrolled_in_subject(c.subject_id)
                          OR public.is_parent_linked_to_subject(c.subject_id)
                      )
                  )
              )
        )
    )
);
