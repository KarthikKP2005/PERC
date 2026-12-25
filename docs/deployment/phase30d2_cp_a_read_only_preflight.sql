-- ==============================================================================
-- PERC Phase 30D.2 — CP-A Strictly Read-Only Preflight Query
-- Target project ref: ytogxunxzpqofpdlwlbe (Mumbai ap-south-1, PG 17.12, Free tier)
--
-- SAFETY:
--   - Single pure SELECT statement returning one JSONB document (`cp_a_preflight`).
--   - Zero INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, TRUNCATE, GRANT, REVOKE,
--     DO blocks, temp tables, or mutating calls.
--   - Safe when supabase_migrations.schema_migrations or public.schema_migrations
--     do not exist (uses to_regclass() guard before conditional query_to_xml()).
--   - Exposes NO passwords, tokens, JWT secrets, API keys, or connection strings.
--   - Safe to paste and run in the Mumbai Supabase Dashboard SQL Editor.
-- ==============================================================================

SELECT jsonb_build_object(
    -- 1. Target database identity & PostgreSQL version
    'target_database', (
        SELECT jsonb_build_object(
            'current_database', current_database(),
            'current_user', current_user,
            'session_user', session_user,
            'version', version(),
            'server_version', current_setting('server_version'),
            'server_version_num', current_setting('server_version_num'),
            'transaction_read_only', current_setting('transaction_read_only'),
            'captured_at_utc', NOW()
        )
    ),

    -- 2. Public schema inventory & conflict detection
    'public_schema', jsonb_build_object(
        'table_count', (
            SELECT count(*) FROM pg_tables WHERE schemaname = 'public'
        ),
        'tables', COALESCE((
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
        'sequences', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object('relname', c.relname, 'owner', pg_get_userbyid(c.relowner))
                ORDER BY c.relname
            )
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relkind = 'S'
        ), '[]'::jsonb),
        'functions', COALESCE((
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
        'views_and_matviews', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object('relname', c.relname, 'relkind', c.relkind, 'owner', pg_get_userbyid(c.relowner))
                ORDER BY c.relname
            )
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relkind IN ('v', 'm')
        ), '[]'::jsonb),
        'non_internal_triggers', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object('table_name', c.relname, 'trigger_name', t.tgname)
                ORDER BY c.relname, t.tgname
            )
            FROM pg_trigger t
            JOIN pg_class c ON c.oid = t.tgrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND NOT t.tgisinternal
        ), '[]'::jsonb),
        'policy_count', (
            SELECT count(*) FROM pg_policies WHERE schemaname = 'public'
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
            WHERE schemaname = 'public'
        ), '[]'::jsonb),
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
        'custom_types', COALESCE((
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
        ), '[]'::jsonb)
    ),

    -- 3. Migration tracking existence & safe conditional record check
    'migration_tracking', jsonb_build_object(
        'supabase_migrations_schema_exists', (to_regnamespace('supabase_migrations') IS NOT NULL),
        'supabase_migrations_table_exists', (to_regclass('supabase_migrations.schema_migrations') IS NOT NULL),
        'public_schema_migrations_table_exists', (to_regclass('public.schema_migrations') IS NOT NULL),
        'supabase_migrations_records_xml', CASE
            WHEN to_regclass('supabase_migrations.schema_migrations') IS NOT NULL
            THEN query_to_xml('SELECT version FROM supabase_migrations.schema_migrations ORDER BY version', FALSE, TRUE, '')::text
            ELSE NULL
        END,
        'public_schema_migrations_records_xml', CASE
            WHEN to_regclass('public.schema_migrations') IS NOT NULL
            THEN query_to_xml('SELECT version FROM public.schema_migrations ORDER BY version', FALSE, TRUE, '')::text
            ELSE NULL
        END
    ),

    -- 4. Pre-existing public.rls_auto_enable() function & ensure_rls event trigger baseline
    'baseline_event_trigger', jsonb_build_object(
        'rls_auto_enable_function', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'oid', p.oid::oid,
                    'signature', format('%I.%I(%s)', n.nspname, p.proname, pg_get_function_identity_arguments(p.oid)),
                    'owner', pg_get_userbyid(p.proowner),
                    'security_definer', p.prosecdef,
                    'config_search_path', COALESCE(array_to_string(p.proconfig, ', '), 'NONE'),
                    'definition', pg_get_functiondef(p.oid),
                    'raw_acl', COALESCE(array_to_string(p.proacl, ', '), '<DEFAULT=PUBLIC:X>'),
                    'exec_public', has_function_privilege('public', p.oid, 'EXECUTE'),
                    'exec_anon', has_function_privilege('anon', p.oid, 'EXECUTE'),
                    'exec_authenticated', has_function_privilege('authenticated', p.oid, 'EXECUTE'),
                    'exec_service_role', has_function_privilege('service_role', p.oid, 'EXECUTE'),
                    'belongs_to_extension', EXISTS (
                        SELECT 1 FROM pg_depend d
                        WHERE d.classid = 'pg_proc'::regclass
                          AND d.objid = p.oid
                          AND d.deptype = 'e'
                          AND d.refclassid = 'pg_extension'::regclass
                    )
                )
                ORDER BY p.oid
            )
            FROM pg_proc p
            JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public' AND p.proname = 'rls_auto_enable'
        ), '[]'::jsonb),
        'ensure_rls_event_triggers', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'evtname', et.evtname,
                    'owner', pg_get_userbyid(et.evtowner),
                    'enabled_state', CASE et.evtenabled
                        WHEN 'O' THEN 'ORIGIN_ENABLED'
                        WHEN 'D' THEN 'DISABLED'
                        WHEN 'R' THEN 'REPLICA'
                        WHEN 'A' THEN 'ALWAYS'
                        ELSE et.evtenabled::text
                    END,
                    'event_type', et.evtevent,
                    'command_tags', COALESCE(to_jsonb(et.evttags), '[]'::jsonb),
                    'referenced_function', format('%I.%I(%s)', fn.nspname, fp.proname, pg_get_function_identity_arguments(fp.oid))
                )
                ORDER BY et.evtname
            )
            FROM pg_event_trigger et
            JOIN pg_proc fp ON fp.oid = et.evtfoid
            JOIN pg_namespace fn ON fn.oid = fp.pronamespace
            WHERE et.evtname = 'ensure_rls'
               OR (fn.nspname = 'public' AND fp.proname = 'rls_auto_enable')
        ), '[]'::jsonb)
    ),

    -- 5. Storage buckets, policies, and conflict checks
    'storage_state', jsonb_build_object(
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
        'learning_materials_bucket_exists', EXISTS (
            SELECT 1 FROM storage.buckets WHERE id = 'learning-materials'
        ),
        'storage_objects_policy_count', (
            SELECT count(*)
            FROM pg_policies
            WHERE schemaname = 'storage' AND tablename = 'objects'
        ),
        'storage_objects_policies', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'policyname', policyname,
                    'cmd', cmd,
                    'permissive', permissive,
                    'roles', roles,
                    'qual', qual,
                    'with_check', with_check
                )
                ORDER BY policyname
            )
            FROM pg_policies
            WHERE schemaname = 'storage' AND tablename = 'objects'
        ), '[]'::jsonb),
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
        ), '[]'::jsonb),
        'total_storage_objects', (SELECT count(*) FROM storage.objects),
        'storage_tables', COALESCE((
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
            WHERE n.nspname = 'storage' AND c.relkind IN ('r', 'p')
        ), '[]'::jsonb)
    ),

    -- 6. Role existence, membership, and postgres privilege context
    'role_and_privilege_context', jsonb_build_object(
        'roles', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'rolname', rolname,
                    'rolsuper', rolsuper,
                    'rolbypassrls', rolbypassrls,
                    'rolcreaterole', rolcreaterole,
                    'rolcreatedb', rolcreatedb,
                    'rolcanlogin', rolcanlogin
                )
                ORDER BY rolname
            )
            FROM pg_roles
            WHERE rolname IN (
                'postgres', 'anon', 'authenticated', 'service_role',
                'supabase_admin', 'supabase_storage_admin', 'supabase_auth_admin', 'dashboard_user'
            )
        ), '[]'::jsonb),
        'memberships', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'parent_role', r.rolname,
                    'member_role', m.rolname,
                    'inherit_option', am.inherit_option,
                    'set_option', am.set_option
                )
                ORDER BY r.rolname, m.rolname
            )
            FROM pg_auth_members am
            JOIN pg_roles r ON r.oid = am.roleid
            JOIN pg_roles m ON m.oid = am.member
            WHERE m.rolname IN ('postgres', 'supabase_storage_admin', 'dashboard_user')
               OR r.rolname IN ('supabase_admin', 'supabase_storage_admin')
        ), '[]'::jsonb),
        'postgres_privileges', jsonb_build_object(
            'public_usage', has_schema_privilege('postgres', 'public', 'USAGE'),
            'public_create', has_schema_privilege('postgres', 'public', 'CREATE'),
            'storage_usage', has_schema_privilege('postgres', 'storage', 'USAGE'),
            'storage_create', has_schema_privilege('postgres', 'storage', 'CREATE'),
            'storage_buckets_insert', has_table_privilege('postgres', 'storage.buckets', 'INSERT'),
            'storage_objects_select', has_table_privilege('postgres', 'storage.objects', 'SELECT'),
            'auth_usage', has_schema_privilege('postgres', 'auth', 'USAGE'),
            'auth_users_references', has_table_privilege('postgres', 'auth.users', 'REFERENCES'),
            'member_of_supabase_admin', pg_has_role('postgres', 'supabase_admin', 'MEMBER'),
            'member_of_supabase_storage_admin', pg_has_role('postgres', 'supabase_storage_admin', 'MEMBER')
        ),
        'default_acls_public', COALESCE((
            SELECT jsonb_agg(
                jsonb_build_object(
                    'defacl_owner', pg_get_userbyid(d.defaclrole),
                    'obj_type', d.defaclobjtype,
                    'acl', array_to_string(d.defaclacl, ', ')
                )
                ORDER BY pg_get_userbyid(d.defaclrole), d.defaclobjtype
            )
            FROM pg_default_acl d
            JOIN pg_namespace n ON n.oid = d.defaclnamespace
            WHERE n.nspname = 'public'
        ), '[]'::jsonb)
    )
) AS cp_a_preflight;
