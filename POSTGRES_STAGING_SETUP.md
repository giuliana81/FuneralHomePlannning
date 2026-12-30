# HereAfter PostgreSQL staging runtime

**Development/staging only. Do not use real family data.** This branch is not deployed. The existing SQLite application remains the default; no records are imported or deleted. The existing private `everguide` foundation remains untouched. The added `hereafter_stage` schema supports the current account and workspace API, not the final normalized production model.

## 1. Apply the additive schema
In the existing development Supabase project's SQL Editor, review and run `database/003_staging_runtime.sql` once. It creates seven runtime tables, enables RLS, and creates a non-login backend role. It does not grant client API access. Do not rerun after success. This schema relies on application-side tenant authorization; its backend role policies do not implement production per-tenant RLS.

## 2. Test locally, without touching your main working folder
From your existing Git checkout in PowerShell:
```powershell
git fetch origin
git worktree add --detach ../HereAfter_Postgres_Stage origin/hereafter/postgres-staging-runtime
cd ../HereAfter_Postgres_Stage
py -m pip install -r requirements.txt
py run_postgres_staging.py --initialize-role --integration-test
```
Use the development project's **session pooler** hostname/username from Connect and downloaded CA certificate path. The script prompts privately for a new random staging role password (save in a password manager) and a one-time administrator password. No credentials belong in GitHub or chat. If already initialized, rerun without `--initialize-role`. The integration test uses fictional accounts, a local email outbox, and verifies persisted data after process restart, access control, and password-reset/session invalidation. It deletes its own fixture accounts on success; a failed run may leave fictional records.

## 3. Staging deployment (only after tests and approval)
Before changing the deployed service, preserve/export any needed disposable test plans. Existing SQLite accounts will not be copied, and a new test account will need to be registered in PostgreSQL. Keep the original staging service configuration until the cutover is approved. Keep existing controlled-recipient Resend setup and staging HTTPS settings. Configure the following privately in Render:
- `HEREAFTER_DB_BACKEND=postgres`
- `HEREAFTER_PG_HOST`: exact session pooler hostname.
- `HEREAFTER_PG_USER`: `hereafter_stage_app.PROJECT_REF` for session pooler.
- `HEREAFTER_PG_PASSWORD`: role password (not administrator password).
- `HEREAFTER_PG_CA`: path to project CA saved as a Render secret file.

Use the dedicated role only; SSL hostname and CA validation are mandatory. No fallback to SQLite when PostgreSQL is explicitly enabled. Keep the restricted staging inbox; verify registration, real email delivery, reset, planning persistence across redeploys, security and recovery before accepting any real family data. Production backup/restore, normalized-schema migration and tenant security review remain separate release gates.
