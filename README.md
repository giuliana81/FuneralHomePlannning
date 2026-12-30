# HereAfter — Version 5 development build

Built from Giuliana's supplied `Version 1.zip`, preserving the original Mulberry & Blush design (#563D50, #AB859B, #E6CFCF), logo, photography, educational guides, existing arrangement builder, funeral home search, checklist and calculator. This is a separate project, not a modification of the uploaded ZIP, ClickUp binder, or live hosted website.

## Start on Windows (VS Code)

1. Extract the ZIP to a new folder. Open the project folder in VS Code (existing folders may still use the former name).
2. Install Python 3.11 or newer if it isn't already installed. In the VS Code terminal, check `py --version`.
3. Run `py server.py` from the folder containing server.py. Or double-click `START_WINDOWS.bat`.
4. Open **http://127.0.0.1:8000** in your browser. Keep the terminal open while using HereAfter.
5. Create a development account with a fictional email (for example family@example.test) and a unique test password at least 12 characters long. Open the newest verification message in `data/mail-outbox/` (an .eml file), open its link, confirm your email, then sign in. No real email is sent by default. Existing accounts must also verify; their planning data is retained.
6. For the funeral professional prototype: open the Planning Space → Settings → Create a workspace → choose professional. Switch between workspaces using the dropdown.
7. For testing family collaboration on this same computer: open a second browser profile or private window, create another fictional account, generate a single-use invitation from Family Circle, and enter that code in the second account's Settings → Join an existing workspace. The invitation is valid for 24 hours.

On macOS/Linux, run `python3 server.py` (or `bash START_MAC_LINUX.sh`).
No npm, external packages or API keys are required; the backend uses the Python standard library and SQLite. Existing Google Fonts and optional Google Maps require internet access.

**Do not open workspace.html directly as a file:** account features require the local server. The original public HTML pages can still be viewed separately, but the full experience starts from the server URL.

## Project structure

- `public/` — original HTML, CSS, JS and images, with updated navigation and entry points.
- `public/workspace.html`, `workspace.js`, `v5.css` — account-backed family and professional UI.
- `public/compass.html`, `compass.js` — free interactive guidance and educational search.
- `public/education.html`, `education.js` — searchable topic library.
- `server.py` — local HTTP API, password hashing, sessions, SQLite, workspace membership and invitations.
- `account_mail.py` — local outbox and optional TLS-protected SMTP test delivery.
- `tests/test_api.py` / `tests/test_auth.py` — end-to-end API tests using an isolated temporary database and mail outbox.
- `tests/test_render.cjs` — JavaScript template smoke tests; requires Node.js only.
- `FEATURE_MATRIX.md` — implemented, partial and unimplemented scope by version.
- `data/` — created at runtime, contains the local database; excluded from the delivered ZIP.

## How the two planning systems work

The original V1 budget, checklists, saved funeral homes and arrangement builder still store data in the browser. The V5 workspace saves records to SQLite under the signed-in account and workspace membership. These are separate stores. Use the explicit “Import Version 1 browser draft” button in Arrangements for drafts saved on the same browser origin; it imports selected preference fields, not all original data. If the original project was opened on a different URL, browser storage is not automatically accessible. Use the existing browser-saved page to review old data. No original stored information has been migrated automatically.

## Testing

From the project root:

```
py -m unittest discover -s tests -v
node tests/test_render.cjs
```

The tests cover email verification, resend, expired/reused links, password reset, session revocation, request throttling, account registration and login, access rejection, CSRF validation, persisted records, optimistic concurrency, single-use invitations, shared editing, access revocation, professional workspace creation, logout and account deletion. JS files passed syntax checks, workspace template smoke tests passed, and static internal links were checked. A Playwright browser test is included in tests/test_auth_browser.cjs; run with Playwright and Chromium installed (set CHROMIUM_PATH if necessary). It could not run in the current environment because the Chromium executable is missing. Desktop/mobile visual validation and manual end-to-end browser interaction remain necessary.

## Test account email verification and password recovery

1. Register a fictional account. Open the newest `.eml` in `data/mail-outbox/` using a mail app or text editor.
2. Open the verification link in the same browser, press **Verify email**, and sign in. If a link expires or you lose it, request another with **Resend verification**.
3. Sign out, choose **Forgot password?**, enter the test email, and open the newest reset message. Choose and confirm a new password.
4. Sign in with the new password. Old passwords and existing sessions no longer work.

Messages are queued locally and should appear shortly. If a text editor displays MIME-encoded long lines, read the message in an email client or decode the latest file with Python:

```powershell
py -c "from email import policy; from email.parser import BytesParser; from pathlib import Path; p=max(Path('data/mail-outbox').glob('*.eml'),key=lambda x:x.stat().st_mtime); print(BytesParser(policy=policy.default).parsebytes(p.read_bytes()).get_body().get_content())"
```

The local outbox is not a production email service and contains sensitive one-use links. Never share, commit, or upload it. Delete old messages after testing. A resend invalidates prior links; verification lasts 24 hours and password recovery lasts 30 minutes. Existing SQLite accounts are migrated in place as unverified; back up the database privately before running the new version.

### Optional real SMTP test (not production)

Only after choosing a test sender and SMTP provider, set these environment variables in your local terminal or secret manager (never in Git):

- `EVERGUIDE_MAIL_MODE=smtp`
- `EVERGUIDE_SMTP_HOST`, `EVERGUIDE_SMTP_USER`, `EVERGUIDE_SMTP_PASSWORD`, `EVERGUIDE_SMTP_FROM`
- `EVERGUIDE_SMTP_TRANSPORT=ssl` (default port 465) or `starttls` (explicitly set `EVERGUIDE_SMTP_PORT=587` if your provider requires it).
- The configured base URL must still be a local loopback address, so links work on the development machine only.

For the initial SMTP test, Resend is a suggested provider (https://resend.com/docs). Use host `smtp.resend.com`, port `465`, username `resend`, SSL transport, and a sending-only API key stored privately as `EVERGUIDE_SMTP_PASSWORD`. Use a sender address at your verified domain. Do not purchase a domain until the name is decided. For development, the emailed link opens the local server on the same computer; remote users require a deployed HTTPS application. Do not expose the development server to the internet.

No delivery provider is configured or verified by this update. Production needs a verified sending domain, real public HTTPS URL, monitored durable delivery, retry handling and a production server.

## Safety and launch limitations

**Development build only. Do not use real client information, medical information, financial accounts, legal documents or sensitive identifiers. Do not deploy this server publicly.**

- Server binds to loopback only, validates API host and origin, and rejects non-development mode. Local HTTP is not production HTTPS. Python http.server is not recommended for production. See PRODUCTION_SECURITY.md.
- Passwords use scrypt hashes and per-account salts; cookie-based sessions expire after eight hours, writes require the local Origin and CSRF token, and workspace membership is checked by the server.
- SQLite is not encrypted at rest, and shared members have full workspace read/edit access. Owner-level access controls cover invitations and revocation. Production needs independent security review, full access roles, logging, encryption, secure file processing, retention policy, backup and recovery, verified live email delivery and MFA.
- Professional workspaces are self-created demonstrations, not verified businesses. No real client intake transmission, live bookings, billing, payments, e-signatures, external messages or integrations are performed.
- Document inventory tracks statuses only; it is intentionally not a document upload vault.
- The education guide is rule-based, not generative AI. The memorial is a private editable/printable draft, not a public memorial page. The funeral-home map supports service, tradition, provider type, accessibility/language, special arrangements, cost and availability search terms. These are sent to Google Maps on submit and are not verified provider filters. Cost estimates are user-entered, not quoted prices.
- Original contact form prepares a message for copying, not sending. Any legal, funeral industry, consumer rights, veteran or Michigan-specific content requires verification and Renee's review before public use.
- Account deletion removes owned workspaces; shared contributions in other people's workspaces can remain. Export before deletion if needed.
- Never include the runtime database in a Git commit or distribute it to another person. Backups should use protected storage and a proper retention policy.

## Launch sequence

1. Giuliana and Renee review the local prototype and feature matrix with fictional data.
2. Validate public educational content, branding, accessibility and mobile layout.
3. Select production hosting, database, verified authentication and secure document storage.
4. Establish consent, role permissions, data handling, privacy policy and legal/industry review.
5. Integrate and test verified provider data, communications, billing and other services.
6. Complete independent security testing and a small controlled funeral-home pilot before launch.

## Render web service

Use a Python web service with the repository root as its working directory.

| Setting | Value |
| --- | --- |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `python server.py` |
| Health Check Path | `/healthz` |

Render supplies `RENDER=true`, `PORT` and `RENDER_EXTERNAL_URL`. The entry point selects Waitress on Render and keeps the local server on loopback elsewhere. Render terminates HTTPS. Leave `EVERGUIDE_BASE_URL` unset for the Render URL, or set it to the exact verified HTTPS custom origin without a path. Only that host serves content. Check the homepage as well as the health endpoint after deployment.

The default Render preview serves public pages only. Account pages and API calls return 503 by design. Browser-only tools still use browser storage. Use fictional data only. See PRODUCTION_SECURITY.md before considering a real launch.

### Optional account staging

Use a single instance with an attached persistent disk mounted at `/var/data`. Configure these in Render's environment settings before enabling staging.

- `EVERGUIDE_DB=/var/data/everguide.db` (verify the disk mount first, an absolute path alone does not guarantee persistence)
- `EVERGUIDE_MAIL_MODE=smtp` and `EVERGUIDE_SMTP_HOST`, `EVERGUIDE_SMTP_USER`, `EVERGUIDE_SMTP_PASSWORD`, `EVERGUIDE_SMTP_FROM` from a test SMTP provider. Keep credentials in Render. Use a plan allowing SMTP and persistent disks.
- Default transport is TLS on port 465. For STARTTLS set `EVERGUIDE_SMTP_TRANSPORT=starttls` and `EVERGUIDE_SMTP_PORT=587`.
- `EVERGUIDE_ENV=staging` enables the account API with secure cookies and HTTPS email links.

Verify delivery, registration, recovery and persistence across restarts with a controlled test inbox. Mail uses an in-memory queue. IP limits use the proxy peer address and may be shared between visitors. This is for limited testing only.

Run `python -m unittest discover -s tests -v` after installing requirements to include the Render startup tests.


### Resend HTTPS API — controlled staging delivery (free Render compatible)

Resend mode uses an HTTPS request to the provider, not SMTP. It sends only to
one controlled test inbox and does not require a new Python dependency.
The default preview still disables the account API. Store credentials only
in Render Environment settings (never commit an API key).

| Environment variable | Value |
| --- | --- |
| `RESEND_API_KEY` | Your sending-only Resend key (secret) |
| `EVERGUIDE_MAIL_MODE` | `resend` |
| `EVERGUIDE_RESEND_FROM` | An address on your verified sender domain, e.g. `HereAfter <no-reply@mail.oureverguide.com>` |
| `EVERGUIDE_RESEND_TEST_RECIPIENT` | Your own controlled inbox; only this email can register or receive account messages in Resend mode |
| `EVERGUIDE_ENV` | `staging` (only when deliberately enabling account testing) |

For a disposable free-tier demo only, explicitly set
`EVERGUIDE_EPHEMERAL_STAGING=true` and `EVERGUIDE_DB=/tmp/everguide-staging.db`.
All test accounts and plans can disappear on restart/redeploy. Never use real
family data, and do not point this mode at an existing database. For a persistent
staging setup leave the ephemeral flag unset and configure and verify a real
disk mounted at /var/data before setting `EVERGUIDE_DB=/var/data/everguide.db`.
Do not resume a suspended service until the owner approves the temporary test.

Test registration, email verification, resend and password reset in your own
inbox; after testing, suspend the service again. The provider accepting an
API request does not establish inbox delivery. Verify manually. Queued mail
is not durable and delivery failures are logged without sensitive details.
Do not consider this production-ready or a substitute for managed PostgreSQL,
backup/restore, launch security or durable delivery monitoring.

Local outbox mode and existing SMTP configuration are unchanged.

## Brand transition

HereAfter is the current product name. The prior EverGuide branding is retained only in historical records and compatibility identifiers: existing `EVERGUIDE_*` environment variables, SQLite file paths, `everguide-v1:` browser storage keys, and the existing verified email domain remain unchanged. This prevents breaking saved plans, account data, and the deployment. Update the sender display name to `HereAfter` on the existing verified domain; switch domains separately after registration and verification. The original logo asset is retained, with only its symbol displayed as an interim mark; final logo selection is separate.
