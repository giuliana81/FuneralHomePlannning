# EverGuide — Version 5 development build

Built from Giuliana's supplied `Version 1.zip`, preserving the original Mulberry & Blush design (#563D50, #AB859B, #E6CFCF), logo, photography, educational guides, existing arrangement builder, funeral home search, checklist and calculator. This is a separate project, not a modification of the uploaded ZIP, ClickUp binder, or live hosted website.

## Start on Windows (VS Code)

1. Extract the ZIP to a new folder. Open **EverGuide_V5** in VS Code.
2. Install Python 3.11 or newer if it isn't already installed. In the VS Code terminal, check `py --version`.
3. Run `py server.py` from the folder containing server.py. Or double-click `START_WINDOWS.bat`.
4. Open **http://127.0.0.1:8000** in your browser. Keep the terminal open while using EverGuide.
5. Create a development account with a fictional email (for example family@example.test) and a unique test password at least 12 characters long. No email is sent.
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
- `tests/test_api.py` — end-to-end API tests using an isolated temporary database.
- `tests/test_render.cjs` — JavaScript template smoke tests; requires Node.js only.
- `FEATURE_MATRIX.md` — implemented, partial and unimplemented scope by version.
- `data/` — created at runtime, contains the local database; excluded from the delivered ZIP.

## How the two planning systems work

The original V1 budget, checklists, saved funeral homes and arrangement builder still store data in the browser. The V5 workspace saves records to SQLite under the signed-in account and workspace membership. These are separate stores. Use the explicit “Import Version 1 browser draft” button in Arrangements for drafts saved on the same browser origin; it imports selected preference fields, not all original data. If the original project was opened on a different URL, browser storage is not automatically accessible. Use the existing browser-saved page to review old data. No original stored information has been migrated automatically.

## Testing

From the project root:

```
py tests/test_api.py
node tests/test_render.cjs
```

The API test covers account registration and login, access rejection, CSRF validation, persisted records, optimistic concurrency, single-use invitations, shared editing, access revocation, professional workspace creation, logout and account deletion. JS files passed syntax checks, workspace template smoke tests passed, and static internal links were checked. A real browser-rendering test was attempted but could not run because the available Chromium launcher had no browser executable. Desktop/mobile visual validation and manual end-to-end browser interaction remain necessary.

## Safety and launch limitations

**Development build only. Do not use real client information, medical information, financial accounts, legal documents or sensitive identifiers. Do not deploy this server publicly.**

- Server binds to loopback only. Local HTTP is not production HTTPS.
- Passwords use scrypt hashes and per-account salts; cookie-based sessions expire after eight hours, writes require the local Origin and CSRF token, and workspace membership is checked by the server.
- SQLite is not encrypted at rest, and shared members have full workspace read/edit access. Owner-level access controls cover invitations and revocation. Production needs independent security review, full access roles, logging, encryption, secure file processing, retention policy, backup and recovery, email verification, recovery and MFA.
- Professional workspaces are self-created demonstrations, not verified businesses. No real client intake transmission, live bookings, billing, payments, e-signatures, external messages or integrations are performed.
- Document inventory tracks statuses only; it is intentionally not a document upload vault.
- The education guide is rule-based, not generative AI. The memorial is a private editable/printable draft, not a public memorial page. The funeral-home map is the original external search, not a verified directory. Cost estimates are user-entered, not quoted prices.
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
