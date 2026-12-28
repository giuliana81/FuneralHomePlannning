# EverGuide — authentication security and release gate

## Implemented in development
- Verify ownership before allowing access to workspace data. Existing accounts migrate to unverified without deleting data.
- Random hashed, purpose-bound one-time links: 24-hour verification, 30-minute reset; replacement invalidates previous links.
- Generic registration, resend and recovery response; persistent per-IP and per-address request limits.
- Password reset invalidates every existing session on that account; normal password and workspace membership checks remain.
- Local-only origin and host checks, CSRF, JSON body limit, request timeout, no-store responses and account page content policy.
- Local mail outbox, optional authenticated SMTP with TLS. No credentials or runtime data committed.

## Release blockers (do not accept real family information)
- Replace Python's development HTTP server with an appropriately configured production web framework/server. Do not expose port 8000. Use TLS, secure cookies and HSTS on the verified production domain.
- Select managed data storage, encryption in transit and at rest, protected secret storage, migrations, tested backups/restoration and retention/deletion procedures.
- Configure and verify transactional email delivery and sender domain, durable delivery queue, rate limits across instances, delivery failure monitoring and abuse protection.
- Independently verify access-control and session behavior, tenant isolation, professional organization verification and least privilege; implement appropriate MFA, audit logs, monitoring and incident response.
- Review privacy/consent with counsel; review dependency and infrastructure vulnerabilities; complete accessibility, browser and mobile flows, penetration testing and a controlled pilot. Do not upload sensitive documents until secure storage and authorization are ready.

## Sources for review
- OWASP Forgot Password Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html
- OWASP Session Management Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html
- Python HTTP server warning: https://docs.python.org/3/library/http.server.html

This is a release checklist, not a certification or guarantee of production security.
