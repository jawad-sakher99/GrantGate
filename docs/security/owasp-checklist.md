# OWASP Top 10 (2021) checklist (NFR-04)

Reviewed 2026-12-10 against the code and the local production stack. Scan results are in
`docs/test-evidence/`.

| Risk | What GrantGate does | Evidence | Open points |
|---|---|---|---|
| A01 Broken access control | Every endpoint checks the role; querysets are limited to the PI team, assigned reviewers, officer and dean; PIs read reviews only through a view without reviewer columns | `test_access.py` (401 and 403 for every route), `test_fr_11_anonymity.py`, visibility tests | none |
| A02 Cryptographic failures | HTTPS only in production, `Secure` and `HttpOnly` cookies, HSTS, no passwords stored | `infra/caddy/Caddyfile`, `config/settings/prod.py` | The local certificate is self-signed |
| A03 Injection | ORM only; the only raw SQL is fixed text in migrations; React escapes output; a content security policy is sent | code review | none |
| A04 Insecure design | Rules in one module and repeated in the database; row locks for counts and for the decision | rule and concurrency tests | none |
| A05 Security misconfiguration | `DEBUG` off, restricted hosts, security headers, API and database ports not published | `manage.py check --deploy` is clean (two checks are handled by Caddy); ZAP baseline | Keycloak runs in development mode and stands in for the university provider |
| A06 Vulnerable components | `pip-audit` and `npm audit` run in CI | CI logs | Python dependencies are version ranges, not hash-pinned |
| A07 Identification and authentication | OpenID Connect with state, nonce and PKCE; issuer, audience and expiry checked; only pre-registered users; 8 hour sessions; sign-out ends the provider session | `test_phase0.py` | Lock-out and multi-factor belong to the identity provider |
| A08 Software and data integrity | Changes go through pull requests and CI; the front end installs from a lock file; call rules are versioned configuration | repository history | Images are pinned by tag, not digest |
| A09 Logging and monitoring | Every call, proposal, assignment, review and decision action is audited; access logs leave out query strings; mail errors are logged without addresses | `test_fr_16_audit.py`, service tests | Failed sign-ins are only in the provider's log; no alerting |
| A10 Server-side request forgery | The server calls only the configured identity provider and mail server; no user-supplied URLs | code review | none |

ZAP baseline result (2026-12-10, `docs/test-evidence/zap-baseline.md`): 0 high, 0 medium, 0 low,
3 informational. It scans without signing in, so signed-in screens rely on the tests above.

Uploads: PDF only (name and content checked), 5 MB limit, random file names, stored outside the
web root, downloaded only through an endpoint that checks visibility.

Not covered: request rate limiting. Add it at the proxy before public exposure.
