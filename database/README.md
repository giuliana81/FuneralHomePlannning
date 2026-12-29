# EverGuide — Shared Database Foundation

**Status:** proposed PostgreSQL development schema and read-only SQLite preflight; not deployed, not yet connected to the website. No provider account, credentials, payment, or real data were created. The existing SQLite site remains unchanged.

## Architecture
Public website, kiosk, director portal and supplier portal → authenticated EverGuide API → private `everguide` PostgreSQL schema. Supabase is a candidate managed PostgreSQL host, not a required dependency. No frontend talks directly to this private schema. Do not add it to exposed Data API schemas. See [Supabase data security](https://supabase.com/docs/guides/database/secure-data) and [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html).

| Domain | Tables | Purpose |
|---|---|---|
| Identity | accounts, organizations, organization_members | Account identity, organization membership and role |
| Family | family_plans, family_members, preferences, plan_tasks, plan_expenses | Private planning, collaboration, budget |
| Directory | funeral_homes, home_services | Location and verified service information; missing data stays unknown |
| Provider | suppliers, supplier_products, home_catalog | Separate supplier catalog and funeral-home-specific prices |
| Consent & cases | family_submissions, cases | Explicit family-to-director submission; isolated by funeral home |
| Kiosk | kiosk_devices, kiosk_sessions | Device assignment and expiring session; no indefinite guest login |
| Estimates | estimates, estimate_items | Price snapshots in integer US cents, no payments or orders |
| Audit | audit_events | Minimal event metadata; never store private notes or tokens in event logs |
| Migration | legacy_workspaces, legacy_members | Preserve original JSON and membership mappings without promoting roles |

## Permissions design (not yet implemented at the API layer)

| Actor | Intended access |
|---|---|
| Public visitor | Educational content and approved directory records only |
| Family plan owner | Own plan, membership control, explicit consent to share selected preferences |
| Family editor / viewer | Assigned plan only; editor can edit, viewer read only; no independent sharing |
| Funeral home director / staff | Assigned organization cases and approved submissions, within role privileges |
| Supplier catalog manager | Own organization catalog only; no family or case access |
| Kiosk guest | Selected offerings and temporary session for assigned funeral home only |
| Platform operator | Minimum operational access; no automatic unrestricted family access |

The schema defines roles, tenant-matched foreign keys and enables deny-by-default row-level security, with no client grants. Table owners and privileged database roles may bypass RLS. The migration administrator is not an application runtime identity. Before use, create a least-privilege backend role, design and test per-request authorization/transaction isolation, and ensure revoking consent prevents subsequent reads and new processing; retention and deletion of lawfully retained case records need policy review. Never use a Supabase service-role key in a browser. Auth subjects are nullable until verified ownership is linked. No passwords, verification flags, invitations, reset tokens, sessions or platform-admin privileges are migrated. Existing SQLite logins continue to work locally; real authentication migration is a separate release. Family submissions are preferences, not authorization for embalming or any service.

## Local development and migration (fictional data only)

1. Keep the current site running against SQLite; take a private backup of the local development database and verify it can be restored. Do not upload it to GitHub. Nothing here requires changing the current site.
2. Create an isolated, disposable PostgreSQL database (PostgreSQL 15+ recommended). Keep credentials in protected environment variables or the provider's secret manager. Apply SQL once with a migration administrator; do not run in an existing production database. This is a fresh-schema migration, not a destructive reset.

   ```sh
   psql -v ON_ERROR_STOP=1 -f database/001_foundation.sql
   psql -v ON_ERROR_STOP=1 -f database/test_foundation.sql
   ```
   Configure the target using private PostgreSQL connection settings before running. Tests use fictional fixtures and roll back.

3. Review the SQLite source without writing to it:

   ```sh
   python database/migrate_legacy.py path/to/fictional-copy.db
   python -m unittest discover -s tests -p 'test_legacy_migration.py' -v
   ```

4. Optional staging rehearsal after installing psycopg 3 in a private development environment. Set `EVERGUIDE_MIGRATION_DSN` privately to the disposable database using TLS verification for remote connections. Run only with fictional records:

   ```sh
   python database/migrate_legacy.py path/to/fictional-copy.db --apply-fictional-data
   ```

   The importer checks foreign-key integrity, validates source data, preserves workspace JSON and membership relationships, and refuses a non-empty staging target. PostgreSQL writes are transactional; the source is opened read-only. It copies only account identity (email, name, legacy ID), not credential or verification state. The import is not a login migration and does not automatically publish submissions or assign staff roles. Never commit runtime data or a DSN.

5. Compare source/target contents and counts in private; test actual PostgreSQL constraints, access denial with non-admin roles, tenant isolation, consent revocation and restore. The SQL integration test is included but requires PostgreSQL and was not executed in the current environment. The target remains disconnected until these checks pass.

## Next implementation milestones

- Select and provision an isolated development project; confirm plan and budget before purchasing anything.
- Design a verified identity transition (account linking/re-enrollment), invitation flow, session protection and least-privilege backend role.
- Implement API routes with explicit object-level permission checks; no browser credentials or arbitrary user-selected roles.
- Convert staged JSON fields to typed tables, preserving unmapped fields until reviewed; add compatibility layer and incremental cutover with rollback.
- Implement consented submission workflow, director cases, kiosk expiry/clear, catalog management, estimates and audit events.
- Complete PostgreSQL integration, cross-tenant adversarial tests, mobile/manual testing, backup restore, production security and real email delivery. Never use real family information before approval.

No supplier integration, payments, legal consent, or production readiness is implied by these migrations.
