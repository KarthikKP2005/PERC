-- ==============================================================================
-- PERC Migration 0003: Supabase Storage Bucket & Policies
-- ==============================================================================

INSERT INTO storage.buckets (id, name, public)
VALUES ('learning-materials', 'learning-materials', FALSE)
ON CONFLICT (id) DO NOTHING;

CREATE POLICY "Authenticated users can read learning materials"
ON storage.objects FOR SELECT
USING (bucket_id = 'learning-materials' AND auth.uid() IS NOT NULL);

CREATE POLICY "Admins and Teachers can upload learning materials"
ON storage.objects FOR INSERT
WITH CHECK (
    bucket_id = 'learning-materials'
    AND public.current_app_role() IN ('admin', 'teacher')
);

CREATE POLICY "Admins and Teachers can update learning materials"
ON storage.objects FOR UPDATE
USING (
    bucket_id = 'learning-materials'
    AND public.current_app_role() IN ('admin', 'teacher')
);
