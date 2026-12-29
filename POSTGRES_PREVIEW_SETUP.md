# EverGuide — PostgreSQL development connection rehearsal
This is an optional development-only connection. It does not migrate existing SQLite accounts or plans, establish production security, or allow the website to access the 22 private production-design tables. Do not use real family information.

## Step 1 — SQL Editor
In the previously created isolated Supabase development project, save a fourth query called **04 - Development Connection Role** and run the entire `database/002_dev_connection_probe.sql` once. This adds a 23rd table used only for the constant fictional probe and a credential-free, NOLOGIN limited role. It does not expose tables to the Data API. If an error occurs, stop, and do not weaken permissions. Never run this in a production project.

## Step 2 — Local files
Use a separate clean copy of the GitHub `everguide/database-foundation` branch. This update includes two replacements (`server.py` and `public/workspace.js`) and new preview files. Apply only if the old two files match the database-foundation branch, or resolve changes manually. Do not overwrite unsaved work. Copy the rest of this archive into the same directory structure. No database file is needed or included.

## Step 3 — Connect privately
Open the Supabase project dashboard, click **Connect**, select **Session pooler** for common IPv4 Windows connections. Copy the HOST and original administrator USER fields, not the whole URL. Port 5432, database postgres. From the project's Database Settings download the official SSL certificate. See https://supabase.com/docs/guides/database/psql and https://supabase.com/docs/guides/database/connecting-to-postgres.

In the local project's VS Code PowerShell terminal, run:

```powershell
py -m pip install -r requirements-postgres-preview.txt
py run_postgres_preview.py --initialize-role --test-only
```

Enter the exact host, the supplied administrator username, certificate path, and a new unique random password (24+ printable ASCII characters, no spaces) for the restricted probe role. Confirm it and enter the original Supabase database password only at the private hidden prompt. The initializer sets the restricted role's login once, using a SCRAM verifier, and does not save credentials. Use your password manager to retain the dedicated role password privately. If initialization succeeds but the probe fails, do NOT rerun initialization; run the following command without that flag. Do not paste credentials into ChatGPT, GitHub, SQL Editor, plaintext files or screenshots.

```powershell
py run_postgres_preview.py --test-only
```

Expected output: dictionary showing ok=True, database=postgresql, fixture_round_trip=True, rolled_back=True, private_table_grants=none. The probe connection is authenticated using the dedicated role and must verify the server certificate and hostname. If it fails, stop and share only the sanitized error type, never passwords or DSNs.

## Step 4 — Website check
After a successful command-line test:
```powershell
py run_postgres_preview.py
```
Visit http://127.0.0.1:8000, sign into a verified fictional local account, open Planning Space > Settings > Development database > Test development database. The endpoint requires local verified authentication and CSRF and returns only a result, never credentials or account data. It writes exactly one constant fictional label and reads it back, then rolls back, verifies no retained row, and closes the database connection. The existing SQLite account and plan data remain local. This is not a new live account system.

## Status
15 offline Python tests (including mock connection/denied roles and the local endpoint), 18 render tests and directory test pass. Actual Supabase connectivity, SQL 002, role provisioning and browser end-to-end check have NOT been run by the assistant. No broad runtime access, no user record migration, and no production deployment. Next: explicit authenticated identity mapping and per-tenant permission policies with a separate application role.
