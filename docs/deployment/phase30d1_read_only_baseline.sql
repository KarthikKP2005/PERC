-- ==============================================================================
-- PERC Phase 30D.1 — Strictly Read-Only Mumbai Staging Baseline Query
-- Target project ref: ytogxunxzpqofpdlwlbe (ap-south-1, PostgreSQL 17.12)
--
-- SAFETY:
--   - Single SELECT statement returning one JSONB document (`mumbai_baseline`).
--   - Zero writes, DDL, DCL, DO blocks, temp tables, or mutating functions.
--   - Does NOT query supabase_migrations.schema_migrations directly (safe even
--     when the supabase_migrations schema does not exist yet).
--   - Exposes NO passwords, tokens, JWT secrets, API keys, or connection strings.
--   - Safe to paste and run in the Mumbai Supabase Dashboard SQL Editor.
-- ==============================================================================

SELECT jsonb_build_object(
    -- 1. Database identity, PostgreSQL version, current user, and session user
    'db_identity', (
        SELECT jsonb_build_object(
            'database', current_database(),
            'pg_version', current_setting('server_version'),
            'pg_version_num', current_setting('server_version_num'),
            'current_user', current_user,
            'session_user', session_user,
            'transaction_read_only', current_setting('transaction_read_only'),
            'captured_at_utc', NOW()
        )
    ),

    -- 2. Installed extensions and versions
    'extensions', COALESCE((
        SELECT jsonb_agg(
            jsonb_build_object(
                'extname', e.extname,
                'extversion', e.extversion,
                'schema', n.nspname
            )
            ORDER BY e.extname
        )
        FROM pg_extension e
        JOIN pg_namespace n ON n.oid = e.extnamespace
    ), '[]'::jsonb),

    -- 3. Public schema table count and table names
    'public_tables_summary', jsonb_build_object(
        'table_count', (
            SELECT count(*)
            FROM pg_tables
            WHERE schemaname = 'public'
        ),
        'table_names', COALESCE((
            SELECT jsonb_agg(tablename ORDER BY tablename)
            FROM pg_tables
            WHERE schemaname = 'public'
        ), '[]'::jsonb)
    ),

    -- 4. Existing migration-history schema/table status (catalog check only; safe if absent)
    'migration_history_status', jsonb_build_object(
        'supabase_migrations_schema_exists', (to_regnamespace('supabase_migrations') IS NOT NULL),
        'schema_migrations_table_exists', (to_regclass('supabase_migrations.schema_migrations') IS NOT NULL)
    ),

    -- 5. Public table owners and RLS enablement status
    'public_tables_detail', COALESCE((
        SELECT jsonb_agg(
            jsonb_build_object(
                'tablename', tablename,
                'tableowner', tableowner,
                'rowsecurity', rowsecurity
            )
            ORDER BY tablename
        )
        FROM pg_tables
        WHERE schemaname = 'public'
    ), '[]'::jsonb),

    -- 6. Existing public policies and policy counts (including duplicate-name check)
    'public_policies', jsonb_build_object(
        'policy_count', (
            SELECT count(*)
            FROM pg_policies
            WHERE schemaname = 'public'
        ),
        'duplicate_policy_names', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object('tablename', tablename, 'policyname', policyname, 'cnt', cnt)
                ORDER BY tablename, policyname
            )
            FROM (
                SELECT tablename, policyname, count(*) AS cnt
                FROM pg_policies
                WHERE schemaname = 'public'
                GROUP BY tablename, policyname
                HAVING count(*) > 1
            ) dups
        ), '[]'::jsonb),
        'policies', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'tablename', tablename,
                    'policyname', policyname,
                    'cmd', cmd,
                    'permissive', permissive,
                    'roles', roles,
                    'qual', qual,
                    'with_check', with_check
                )
                ORDER BY tablename, policyname
            )
            FROM pg_policies
            WHERE schemaname = 'public'
        ), '[]'::jsonb)
    ),

    -- 7. Custom public functions and EXECUTE privileges for PUBLIC, anon, authenticated, service_role
    'public_custom_functions', COALESCE((
        SELECT jsonb_agg(
            jsonb_build_object(
                'proname', p.proname,
                'identity_args', pg_get_function_identity_arguments(p.oid),
                'owner', pg_get_userbyid(p.proowner),
                'security_definer', p.prosecdef,
                'config', COALESCE(array_to_string(p.proconfig, ', '), 'NONE'),
                'exec_public', has_function_privilege('public', p.oid, 'EXECUTE'),
                'exec_anon', has_function_privilege('anon', p.oid, 'EXECUTE'),
                'exec_authenticated', has_function_privilege('authenticated', p.oid, 'EXECUTE'),
                'exec_service_role', has_function_privilege('service_role', p.oid, 'EXECUTE')
            )
            ORDER BY p.proname, pg_get_function_identity_arguments(p.oid)
        )
        FROM pg_proc p
        JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public'
    ), '[]'::jsonb),

    -- 8. Relevant public table grants (explicit ACLs) and default privileges (pg_default_acl)
    'public_grants_and_default_acls', jsonb_build_object(
        'explicit_public_table_acls', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'relname', c.relname,
                    'acl', array_to_string(c.relacl, ', ')
                )
                ORDER BY c.relname
            )
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
              AND c.relkind IN ('r', 'p')
              AND c.relacl IS NOT NULL
        ), '[]'::jsonb),
        'default_acls', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'schema_name', COALESCE(n.nspname, '<GLOBAL>'),
                    'defacl_owner', pg_get_userbyid(d.defaclrole),
                    'obj_type', d.defaclobjtype,
                    'acl', array_to_string(d.defaclacl, ', ')
                )
                ORDER BY COALESCE(n.nspname, '<GLOBAL>'), pg_get_userbyid(d.defaclrole), d.defaclobjtype
            )
            FROM pg_default_acl d
            LEFT JOIN pg_namespace n ON n.oid = d.defaclnamespace
            WHERE n.nspname IN ('public', 'storage', 'auth')
               OR d.defaclnamespace = 0
        ), '[]'::jsonb)
    ),

    -- 9. Storage table count, owners, and RLS status
    'storage_tables', jsonb_build_object(
        'table_count', (
            SELECT count(*)
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'storage'
              AND c.relkind IN ('r', 'p')
        ),
        'tables', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'relname', c.relname,
                    'owner_role', pg_get_userbyid(c.relowner),
                    'rls_enabled', c.relrowsecurity
                )
                ORDER BY c.relname
            )
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'storage'
              AND c.relkind IN ('r', 'p')
        ), '[]'::jsonb)
    ),

    -- 10. Existing Storage policies (commands, roles, USING, and WITH CHECK)
    'storage_policies', jsonb_build_object(
        'policy_count', (
            SELECT count(*)
            FROM pg_policies
            WHERE schemaname = 'storage'
        ),
        'policies', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'tablename', tablename,
                    'policyname', policyname,
                    'cmd', cmd,
                    'permissive', permissive,
                    'roles', roles,
                    'qual', qual,
                    'with_check', with_check
                )
                ORDER BY tablename, policyname
            )
            FROM pg_policies
            WHERE schemaname = 'storage'
        ), '[]'::jsonb)
    ),

    -- 11. Existing Storage buckets and aggregate object counts (no object paths/PII)
    'storage_buckets_and_objects', jsonb_build_object(
        'buckets', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'id', id,
                    'name', name,
                    'public', public,
                    'file_size_limit', file_size_limit,
                    'allowed_mime_types', allowed_mime_types
                )
                ORDER BY id
            )
            FROM storage.buckets
        ), '[]'::jsonb),
        'total_storage_objects', (SELECT count(*) FROM storage.objects),
        'object_counts_by_bucket', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object('bucket_id', bucket_id, 'object_count', cnt)
                ORDER BY bucket_id
            )
            FROM (
                SELECT bucket_id, count(*) AS cnt
                FROM storage.objects
                GROUP BY bucket_id
            ) obj_counts
        ), '[]'::jsonb)
    ),

    -- 12. Relevant schema, table, and role-membership privileges for postgres & supabase_storage_admin
    'postgres_privileges', (
        SELECT jsonb_build_object(
            'postgres_is_superuser', r.rolsuper,
            'postgres_bypass_rls', r.rolbypassrls,
            'public_usage', has_schema_privilege('postgres', 'public', 'USAGE'),
            'public_create', has_schema_privilege('postgres', 'public', 'CREATE'),
            'storage_usage', has_schema_privilege('postgres', 'storage', 'USAGE'),
            'storage_create', has_schema_privilege('postgres', 'storage', 'CREATE'),
            'storage_buckets_insert', has_table_privilege('postgres', 'storage.buckets', 'INSERT'),
            'storage_objects_select', has_table_privilege('postgres', 'storage.objects', 'SELECT'),
            'auth_usage', has_schema_privilege('postgres', 'auth', 'USAGE'),
            'auth_users_references', has_table_privilege('postgres', 'auth.users', 'REFERENCES'),
            'member_of_supabase_admin', pg_has_role('postgres', 'supabase_admin', 'MEMBER'),
            'member_of_supabase_storage_admin', pg_has_role('postgres', 'supabase_storage_admin', 'MEMBER'),
            'storage_admin_auth_usage', has_schema_privilege('supabase_storage_admin', 'auth', 'USAGE'),
            'storage_admin_public_usage', has_schema_privilege('supabase_storage_admin', 'public', 'USAGE'),
            'storage_objects_owner_col_type', (
                SELECT data_type
                FROM information_schema.columns
                WHERE table_schema = 'storage' AND table_name = 'objects' AND column_name = 'owner'
            ),
            'storage_objects_owner_id_col_type', (
                SELECT data_type
                FROM information_schema.columns
                WHERE table_schema = 'storage' AND table_name = 'objects' AND column_name = 'owner_id'
            )
        )
        FROM pg_roles r
        WHERE r.rolname = 'postgres'
    ),

    -- 13. Unexpected objects that could conflict with the approved migration sequence
    'potential_conflicts', jsonb_build_object(
        'public_non_internal_triggers', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object('table_name', c.relname, 'trigger_name', t.tgname)
                ORDER BY c.relname, t.tgname
            )
            FROM pg_trigger t
            JOIN pg_class c ON c.oid = t.tgrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND NOT t.tgisinternal
        ), '[]'::jsonb),
        'public_sequences', COALESCE((
            SELECT jsonb_agg(c.relname ORDER BY c.relname)
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relkind = 'S'
        ), '[]'::jsonb),
        'public_views_and_matviews', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object('relname', c.relname, 'relkind', c.relkind)
                ORDER BY c.relname
            )
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relkind IN ('v', 'm')
        ), '[]'::jsonb),
        'public_custom_types', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object('typname', t.typname, 'typtype', t.typtype)
                ORDER BY t.typname
            )
            FROM pg_type t
            JOIN pg_namespace n ON n.oid = t.typnamespace
            WHERE n.nspname = 'public'
              AND t.typtype IN ('e', 'd', 'c')
              AND NOT EXISTS (
                  SELECT 1 FROM pg_class c WHERE c.reltype = t.oid AND c.relkind IN ('r', 'p', 'v', 'm', 'S')
              )
        ), '[]'::jsonb),
        'learning_materials_bucket_exists', EXISTS (
            SELECT 1 FROM storage.buckets WHERE id = 'learning-materials'
        ),
        'conflicting_storage_policy_names', COALESCE((
            SELECT jsonb_agg(policyname ORDER BY policyname)
            FROM pg_policies
            WHERE schemaname = 'storage'
              AND tablename = 'objects'
              AND policyname IN (
                  'Authenticated users can read learning materials',
                  'Scoped users can read authorized learning materials',
                  'Admins and Teachers can upload learning materials',
                  'Admins and Teachers can update learning materials'
              )
        ), '[]'::jsonb)
    )
) AS mumbai_baseline;
