-- DEV ONLY: separate, narrowly scoped role for a fictional connection probe.
-- Run once in the isolated EverGuide development project after 001.
BEGIN;
CREATE ROLE everguide_dev_probe NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
CREATE TABLE everguide.dev_connection_probe (
    id uuid PRIMARY KEY,
    label text NOT NULL CHECK (label = 'EverGuide fictional connection test')
);
ALTER TABLE everguide.dev_connection_probe ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON everguide.dev_connection_probe FROM PUBLIC;
-- No access to existing family/account/case tables is granted.
DO $$
DECLARE r text;
BEGIN
  FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
      EXECUTE format('REVOKE ALL ON everguide.dev_connection_probe FROM %I',r);
    END IF;
  END LOOP;
END $$;
GRANT USAGE ON SCHEMA everguide TO everguide_dev_probe;
GRANT SELECT, INSERT ON everguide.dev_connection_probe TO everguide_dev_probe;
CREATE POLICY probe_insert ON everguide.dev_connection_probe FOR INSERT TO everguide_dev_probe
    WITH CHECK (label = 'EverGuide fictional connection test');
CREATE POLICY probe_select ON everguide.dev_connection_probe FOR SELECT TO everguide_dev_probe
    USING (label = 'EverGuide fictional connection test');
COMMIT;
