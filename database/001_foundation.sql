-- EverGuide database foundation v1. Apply to a NEW development PostgreSQL database.
-- No real user data. No public API grants or changes to existing application tables.
BEGIN;
CREATE SCHEMA everguide;
REVOKE ALL ON SCHEMA everguide FROM PUBLIC;
SET LOCAL search_path = everguide, pg_catalog;

CREATE TABLE accounts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    auth_subject uuid UNIQUE, -- attach only after independently verified authentication
    legacy_id bigint UNIQUE,
    email text NOT NULL UNIQUE CHECK (email = lower(btrim(email)) AND length(email) BETWEEN 3 AND 254),
    display_name text NOT NULL CHECK (length(btrim(display_name)) BETWEEN 1 AND 80),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE organizations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    kind text NOT NULL CHECK (kind IN ('funeral_home','supplier')),
    name text NOT NULL CHECK (length(btrim(name)) BETWEEN 1 AND 200),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id,kind)
);
CREATE TABLE organization_members (
    organization_id uuid NOT NULL,
    organization_kind text NOT NULL,
    account_id uuid NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    role text NOT NULL,
    PRIMARY KEY (organization_id,account_id),
    FOREIGN KEY (organization_id,organization_kind) REFERENCES organizations(id,kind) ON DELETE CASCADE,
    CHECK ((organization_kind='funeral_home' AND role IN ('owner','director','staff'))
        OR (organization_kind='supplier' AND role IN ('owner','catalog_manager')))
);
CREATE TABLE funeral_homes (
    organization_id uuid PRIMARY KEY,
    organization_kind text NOT NULL DEFAULT 'funeral_home' CHECK (organization_kind='funeral_home'),
    address text,
    city text,
    region text,
    postal_code text,
    phone text,
    website text,
    verified_at timestamptz,
    FOREIGN KEY (organization_id,organization_kind) REFERENCES organizations(id,kind) ON DELETE CASCADE
);
CREATE TABLE suppliers (
    organization_id uuid PRIMARY KEY,
    organization_kind text NOT NULL DEFAULT 'supplier' CHECK (organization_kind='supplier'),
    website text,
    verified_at timestamptz,
    FOREIGN KEY (organization_id,organization_kind) REFERENCES organizations(id,kind) ON DELETE CASCADE
);
CREATE TABLE family_plans (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id uuid NOT NULL REFERENCES accounts(id),
    title text NOT NULL CHECK (length(btrim(title)) BETWEEN 1 AND 200),
    status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','archived')),
    revision bigint NOT NULL DEFAULT 0 CHECK (revision >= 0),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE family_members (
    plan_id uuid NOT NULL REFERENCES family_plans(id) ON DELETE CASCADE,
    account_id uuid NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    role text NOT NULL CHECK (role IN ('editor','viewer')),
    PRIMARY KEY (plan_id, account_id)
);
CREATE TABLE preferences (
    plan_id uuid PRIMARY KEY REFERENCES family_plans(id) ON DELETE CASCADE,
    disposition text CHECK (disposition IN ('burial','cremation','other','undecided')),
    embalming text CHECK (embalming IN ('preferred','not_preferred','undecided')),
    service_style text,
    venue text,
    cultural_preferences text,
    notes text,
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE plan_tasks (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id uuid NOT NULL REFERENCES family_plans(id) ON DELETE CASCADE,
    title text NOT NULL CHECK (length(btrim(title)) BETWEEN 1 AND 200),
    completed boolean NOT NULL DEFAULT false,
    due_on date
);
CREATE TABLE plan_expenses (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id uuid NOT NULL REFERENCES family_plans(id) ON DELETE CASCADE,
    description text NOT NULL,
    amount_cents bigint NOT NULL CHECK (amount_cents >= 0),
    currency text NOT NULL DEFAULT 'USD' CHECK (currency='USD')
);
-- Future source data: unknown service attributes remain NULL. No inferred verification.
CREATE TABLE home_services (
    funeral_home_id uuid NOT NULL REFERENCES funeral_homes(organization_id) ON DELETE CASCADE,
    service_code text NOT NULL CHECK (service_code IN ('burial','cremation','embalming','memorial','accessible','cultural_accommodations')),
    available boolean,
    source_url text,
    checked_at timestamptz,
    PRIMARY KEY (funeral_home_id, service_code),
    CHECK (available IS NULL OR (source_url IS NOT NULL AND checked_at IS NOT NULL))
);
CREATE TABLE supplier_products (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    supplier_id uuid NOT NULL REFERENCES suppliers(organization_id),
    sku text NOT NULL,
    name text NOT NULL,
    category text NOT NULL CHECK (category IN ('casket','urn','keepsake','other')),
    description text,
    active boolean NOT NULL DEFAULT false,
    UNIQUE (supplier_id,sku)
);
CREATE TABLE home_catalog (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    funeral_home_id uuid NOT NULL REFERENCES funeral_homes(organization_id),
    product_id uuid REFERENCES supplier_products(id),
    name text NOT NULL,
    category text NOT NULL CHECK (category IN ('service','casket','urn','keepsake','other')),
    price_cents bigint NOT NULL CHECK (price_cents >= 0),
    currency text NOT NULL DEFAULT 'USD' CHECK (currency='USD'),
    active boolean NOT NULL DEFAULT false,
    UNIQUE (funeral_home_id,id)
);
-- Only an explicitly selected, consented snapshot can be shared, never the entire plan.
CREATE TABLE family_submissions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id uuid NOT NULL REFERENCES family_plans(id),
    funeral_home_id uuid NOT NULL REFERENCES funeral_homes(organization_id),
    submitted_by uuid NOT NULL REFERENCES accounts(id),
    snapshot jsonb NOT NULL CHECK (jsonb_typeof(snapshot)='object'),
    consent_version text NOT NULL,
    consented_at timestamptz NOT NULL,
    revoked_at timestamptz CHECK (revoked_at IS NULL OR revoked_at >= consented_at),
    UNIQUE (funeral_home_id,id)
);
CREATE TABLE cases (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    funeral_home_id uuid NOT NULL REFERENCES funeral_homes(organization_id),
    submission_id uuid UNIQUE,
    case_reference text NOT NULL,
    stage text NOT NULL DEFAULT 'new' CHECK (stage IN ('new','review','consultation','arrangements','complete','closed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (funeral_home_id,id),
    UNIQUE (funeral_home_id,case_reference),
    FOREIGN KEY (funeral_home_id,submission_id) REFERENCES family_submissions(funeral_home_id,id)
);
CREATE TABLE kiosk_devices (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    funeral_home_id uuid NOT NULL REFERENCES funeral_homes(organization_id),
    label text NOT NULL,
    active boolean NOT NULL DEFAULT false,
    UNIQUE (funeral_home_id,id)
);
CREATE TABLE kiosk_sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    funeral_home_id uuid NOT NULL,
    device_id uuid NOT NULL,
    case_id uuid,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    ended_at timestamptz,
    UNIQUE (funeral_home_id,id),
    FOREIGN KEY (funeral_home_id,device_id) REFERENCES kiosk_devices(funeral_home_id,id),
    FOREIGN KEY (funeral_home_id,case_id) REFERENCES cases(funeral_home_id,id),
    CHECK (expires_at > created_at AND expires_at <= created_at + interval '24 hours'),
    CHECK (ended_at IS NULL OR ended_at >= created_at)
);
CREATE TABLE estimates (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    funeral_home_id uuid NOT NULL REFERENCES funeral_homes(organization_id),
    case_id uuid,
    kiosk_session_id uuid,
    status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','reviewed','void')),
    currency text NOT NULL DEFAULT 'USD' CHECK (currency='USD'),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (funeral_home_id,id),
    FOREIGN KEY (funeral_home_id,case_id) REFERENCES cases(funeral_home_id,id),
    FOREIGN KEY (funeral_home_id,kiosk_session_id) REFERENCES kiosk_sessions(funeral_home_id,id),
    CHECK (case_id IS NOT NULL OR kiosk_session_id IS NOT NULL)
);
CREATE TABLE estimate_items (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    funeral_home_id uuid NOT NULL,
    estimate_id uuid NOT NULL,
    catalog_id uuid NOT NULL,
    description_snapshot text NOT NULL,
    unit_price_cents bigint NOT NULL CHECK (unit_price_cents >= 0),
    quantity integer NOT NULL CHECK (quantity BETWEEN 1 AND 10000),
    FOREIGN KEY (funeral_home_id,estimate_id) REFERENCES estimates(funeral_home_id,id) ON DELETE CASCADE,
    FOREIGN KEY (funeral_home_id,catalog_id) REFERENCES home_catalog(funeral_home_id,id)
);
CREATE TABLE audit_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    actor_id uuid REFERENCES accounts(id) ON DELETE SET NULL,
    organization_id uuid REFERENCES organizations(id),
    event_type text NOT NULL,
    target_id uuid,
    occurred_at timestamptz NOT NULL DEFAULT now()
);
-- Lossless staging for legacy workspace payloads; no automatic authorization or promotion.
CREATE TABLE legacy_workspaces (
    legacy_id bigint PRIMARY KEY,
    owner_id uuid NOT NULL REFERENCES accounts(id),
    name text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('family','professional')),
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload)='object'),
    revision bigint NOT NULL CHECK (revision>=0)
);
CREATE TABLE legacy_members (
    legacy_space_id bigint NOT NULL REFERENCES legacy_workspaces(legacy_id) ON DELETE CASCADE,
    account_id uuid NOT NULL REFERENCES accounts(id),
    PRIMARY KEY (legacy_space_id,account_id)
);
CREATE INDEX family_plans_owner_idx ON family_plans(owner_id);
CREATE INDEX family_members_account_idx ON family_members(account_id);
CREATE INDEX org_members_account_idx ON organization_members(account_id);
CREATE INDEX cases_home_stage_idx ON cases(funeral_home_id,stage);
CREATE INDEX submissions_plan_idx ON family_submissions(plan_id);
CREATE INDEX products_supplier_idx ON supplier_products(supplier_id);
CREATE INDEX catalog_home_idx ON home_catalog(funeral_home_id,active);
CREATE INDEX estimate_items_estimate_idx ON estimate_items(funeral_home_id,estimate_id);
CREATE INDEX kiosk_sessions_expiry_idx ON kiosk_sessions(expires_at);
-- Deny all direct client access. No RLS policies until authenticated API design is tested.
REVOKE ALL ON ALL TABLES IN SCHEMA everguide FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA everguide FROM PUBLIC;
DO $$
DECLARE t record; r text;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables WHERE schemaname='everguide' LOOP
    EXECUTE format('ALTER TABLE everguide.%I ENABLE ROW LEVEL SECURITY',t.tablename);
  END LOOP;
  FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
      EXECUTE format('REVOKE ALL ON SCHEMA everguide FROM %I',r);
      EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA everguide FROM %I',r);
      EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA everguide FROM %I',r);
    END IF;
  END LOOP;
END $$;
COMMIT;
