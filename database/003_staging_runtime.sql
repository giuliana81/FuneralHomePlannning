-- HereAfter staging runtime: new isolated schema in the existing development project.
-- No changes to the existing everguide foundation, no imported records, no secrets.
-- Run once as migration administrator in the DEVELOPMENT project only.
BEGIN;
CREATE ROLE hereafter_stage_app NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOREPLICATION;
CREATE SCHEMA hereafter_stage;
REVOKE ALL ON SCHEMA hereafter_stage FROM PUBLIC;
SET LOCAL search_path = hereafter_stage, pg_catalog;

CREATE TABLE users (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 email text UNIQUE NOT NULL CHECK (email=lower(btrim(email)) AND length(email) BETWEEN 3 AND 254),
 name text NOT NULL CHECK(length(btrim(name)) BETWEEN 1 AND 80),
 salt text NOT NULL CHECK(length(salt)=32),
 pw text NOT NULL CHECK(length(pw)=128),
 email_verified integer NOT NULL DEFAULT 0 CHECK(email_verified IN (0,1))
);
CREATE TABLE sessions (
 token text PRIMARY KEY, uid integer NOT NULL REFERENCES users ON DELETE CASCADE,
 csrf text NOT NULL, expiry bigint NOT NULL
);
CREATE TABLE spaces (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 name text NOT NULL CHECK(length(btrim(name)) BETWEEN 1 AND 100),
 kind text NOT NULL CHECK(kind IN ('family','professional')),
 owner integer NOT NULL REFERENCES users ON DELETE CASCADE,
 data text NOT NULL DEFAULT '{}' CHECK(jsonb_typeof(data::jsonb)='object'),
 rev bigint NOT NULL DEFAULT 0 CHECK(rev>=0)
);
CREATE TABLE members (
 sid integer NOT NULL REFERENCES spaces ON DELETE CASCADE,
 uid integer NOT NULL REFERENCES users ON DELETE CASCADE,
 PRIMARY KEY(sid,uid)
);
CREATE TABLE invites (
 code text PRIMARY KEY, sid integer NOT NULL REFERENCES spaces ON DELETE CASCADE, expiry bigint NOT NULL
);
CREATE TABLE account_tokens (
 digest text PRIMARY KEY, uid integer NOT NULL REFERENCES users ON DELETE CASCADE,
 purpose text NOT NULL CHECK(purpose IN ('verify','reset')), expiry bigint NOT NULL,
 UNIQUE(uid,purpose)
);
CREATE TABLE auth_limits (key text PRIMARY KEY, "window" bigint NOT NULL, count integer NOT NULL CHECK(count>0));
CREATE INDEX sessions_uid_idx ON sessions(uid);
CREATE INDEX spaces_owner_idx ON spaces(owner);
CREATE INDEX members_uid_idx ON members(uid);
CREATE INDEX invites_sid_idx ON invites(sid);
CREATE INDEX auth_limits_window_idx ON auth_limits("window");

-- No client grants. This single backend role can access staging API tables only;
-- tenant authorization is enforced in the existing application API, not by
-- these service-role policies. This is NOT the production tenant-isolation design.
REVOKE ALL ON ALL TABLES IN SCHEMA hereafter_stage FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA hereafter_stage FROM PUBLIC;
DO $$
DECLARE t record; r text;
BEGIN
 FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
   EXECUTE format('REVOKE ALL ON SCHEMA hereafter_stage FROM %I',r);
   EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA hereafter_stage FROM %I',r);
   EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA hereafter_stage FROM %I',r);
  END IF;
 END LOOP;
 FOR t IN SELECT tablename FROM pg_tables WHERE schemaname='hereafter_stage' LOOP
  EXECUTE format('ALTER TABLE hereafter_stage.%I ENABLE ROW LEVEL SECURITY',t.tablename);
  EXECUTE format('CREATE POLICY staging_backend ON hereafter_stage.%I FOR ALL TO hereafter_stage_app USING (true) WITH CHECK (true)',t.tablename);
 END LOOP;
END $$;
GRANT USAGE ON SCHEMA hereafter_stage TO hereafter_stage_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA hereafter_stage TO hereafter_stage_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA hereafter_stage TO hereafter_stage_app;
COMMIT;
