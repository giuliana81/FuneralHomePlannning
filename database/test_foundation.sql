-- Run only in a disposable test database after 001_foundation.sql.
-- Fixtures are rolled back. Failing assertions stop psql with ON_ERROR_STOP=1.
BEGIN;
SET LOCAL search_path=everguide,pg_catalog;
DO $$
DECLARE a uuid; h uuid; h2 uuid; s uuid; p uuid; sub uuid; sub2 uuid; ca uuid; cat uuid; est uuid;
BEGIN
  INSERT INTO accounts(email,display_name) VALUES ('fictional@example.test','Fictional') RETURNING id INTO a;
  INSERT INTO organizations(kind,name) VALUES ('funeral_home','Demo Home A') RETURNING id INTO h;
  INSERT INTO organizations(kind,name) VALUES ('funeral_home','Demo Home B') RETURNING id INTO h2;
  INSERT INTO organizations(kind,name) VALUES ('supplier','Demo Supplier') RETURNING id INTO s;
  INSERT INTO funeral_homes(organization_id) VALUES(h),(h2);
  INSERT INTO suppliers(organization_id) VALUES(s);
  INSERT INTO family_plans(owner_id,title) VALUES(a,'Demo plan') RETURNING id INTO p;
  INSERT INTO family_submissions(plan_id,funeral_home_id,submitted_by,snapshot,consent_version,consented_at)
    VALUES(p,h,a,'{"disposition":"undecided"}','test-v1',now()) RETURNING id INTO sub;
  INSERT INTO cases(funeral_home_id,submission_id,case_reference) VALUES(h,sub,'DEMO-1') RETURNING id INTO ca;
  INSERT INTO family_submissions(plan_id,funeral_home_id,submitted_by,snapshot,consent_version,consented_at)
    VALUES(p,h,a,'{}','test-v1',now()) RETURNING id INTO sub2;
  INSERT INTO home_catalog(funeral_home_id,name,category,price_cents) VALUES(h2,'Demo product','urn',1000) RETURNING id INTO cat;
  INSERT INTO estimates(funeral_home_id,case_id) VALUES(h,ca) RETURNING id INTO est;
  BEGIN
    INSERT INTO organization_members VALUES(s,'supplier',a,'director');
    RAISE EXCEPTION 'supplier director role unexpectedly accepted';
  EXCEPTION WHEN check_violation THEN NULL; END;
  BEGIN
    INSERT INTO cases(funeral_home_id,submission_id,case_reference) VALUES(h2,sub2,'DEMO-2');
    RAISE EXCEPTION 'cross-home submission unexpectedly accepted';
  EXCEPTION WHEN foreign_key_violation THEN NULL; END;
  BEGIN
    INSERT INTO estimate_items(funeral_home_id,estimate_id,catalog_id,description_snapshot,unit_price_cents,quantity)
      VALUES(h,est,cat,'Wrong home',1000,1);
    RAISE EXCEPTION 'cross-home item unexpectedly accepted';
  EXCEPTION WHEN foreign_key_violation THEN NULL; END;
  BEGIN
    INSERT INTO home_services(funeral_home_id,service_code,available) VALUES(h,'burial',true);
    RAISE EXCEPTION 'unverified service unexpectedly accepted';
  EXCEPTION WHEN check_violation THEN NULL; END;
  IF EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
     WHERE n.nspname='everguide' AND c.relkind='r' AND NOT c.relrowsecurity) THEN
    RAISE EXCEPTION 'RLS missing';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='anon') THEN
    IF has_schema_privilege('anon','everguide','USAGE') THEN
      RAISE EXCEPTION 'anonymous schema access unexpectedly granted';
    END IF;
  END IF;
END $$;
ROLLBACK;
