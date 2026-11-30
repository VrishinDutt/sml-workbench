CREATE TABLE IF NOT EXISTS aat_run (
 id uuid PRIMARY KEY, mode text NOT NULL CHECK (mode IN ('history','compare')),
 state text NOT NULL CHECK (state IN ('RUNNING','COMPLETED','FAILED')),
 created_at timestamptz NOT NULL DEFAULT now(), result jsonb, reason text,
 CHECK ((state = 'COMPLETED') = (result IS NOT NULL))
);
