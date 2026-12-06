BEGIN;

ALTER TABLE public.sugerencias
    ADD COLUMN IF NOT EXISTS user_id uuid;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'sugerencias_user_id_fkey'
          AND conrelid = 'public.sugerencias'::regclass
    ) THEN
        ALTER TABLE public.sugerencias
            ADD CONSTRAINT sugerencias_user_id_fkey
            FOREIGN KEY (user_id)
            REFERENCES auth.users (id)
            ON DELETE SET NULL;
    END IF;
END
$$;

CREATE INDEX IF NOT EXISTS sugerencias_user_id_idx
    ON public.sugerencias (user_id);

ALTER TABLE public.sugerencias ENABLE ROW LEVEL SECURITY;

GRANT SELECT ON public.sugerencias TO anon, authenticated;
REVOKE INSERT, UPDATE, DELETE ON public.sugerencias FROM anon, PUBLIC;
GRANT INSERT, UPDATE, DELETE ON public.sugerencias TO authenticated;

DO $$
DECLARE
    secuencia_id regclass;
BEGIN
    secuencia_id := pg_get_serial_sequence(
        'public.sugerencias',
        'id'
    )::regclass;
    IF secuencia_id IS NOT NULL THEN
        EXECUTE format(
            'GRANT USAGE, SELECT ON SEQUENCE %s TO authenticated',
            secuencia_id
        );
    END IF;
END
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = 'public'
          AND tablename = 'sugerencias'
          AND policyname = 'app_sugerencias_public_read'
    ) THEN
        CREATE POLICY app_sugerencias_public_read
            ON public.sugerencias
            FOR SELECT
            TO anon, authenticated
            USING (true);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = 'public'
          AND tablename = 'sugerencias'
          AND policyname = 'app_sugerencias_owner_insert'
    ) THEN
        CREATE POLICY app_sugerencias_owner_insert
            ON public.sugerencias
            FOR INSERT
            TO authenticated
            WITH CHECK (user_id = (select auth.uid()));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = 'public'
          AND tablename = 'sugerencias'
          AND policyname = 'app_sugerencias_owner_insert_guard'
    ) THEN
        CREATE POLICY app_sugerencias_owner_insert_guard
            ON public.sugerencias
            AS RESTRICTIVE
            FOR INSERT
            TO authenticated
            WITH CHECK (user_id = (select auth.uid()));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = 'public'
          AND tablename = 'sugerencias'
          AND policyname = 'app_sugerencias_owner_update'
    ) THEN
        CREATE POLICY app_sugerencias_owner_update
            ON public.sugerencias
            FOR UPDATE
            TO authenticated
            USING (user_id = (select auth.uid()))
            WITH CHECK (user_id = (select auth.uid()));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = 'public'
          AND tablename = 'sugerencias'
          AND policyname = 'app_sugerencias_owner_update_guard'
    ) THEN
        CREATE POLICY app_sugerencias_owner_update_guard
            ON public.sugerencias
            AS RESTRICTIVE
            FOR UPDATE
            TO authenticated
            USING (user_id = (select auth.uid()))
            WITH CHECK (user_id = (select auth.uid()));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = 'public'
          AND tablename = 'sugerencias'
          AND policyname = 'app_sugerencias_owner_delete'
    ) THEN
        CREATE POLICY app_sugerencias_owner_delete
            ON public.sugerencias
            FOR DELETE
            TO authenticated
            USING (user_id = (select auth.uid()));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = 'public'
          AND tablename = 'sugerencias'
          AND policyname = 'app_sugerencias_owner_delete_guard'
    ) THEN
        CREATE POLICY app_sugerencias_owner_delete_guard
            ON public.sugerencias
            AS RESTRICTIVE
            FOR DELETE
            TO authenticated
            USING (user_id = (select auth.uid()));
    END IF;
END
$$;

COMMIT;
