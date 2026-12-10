# GrantGate v1.0.0

Runs one internal research-grant call online, from submission to award, and enforces the
conflict-of-interest, load, fund and reviewer-anonymity rules.

## Requirements delivered

FR-01, FR-02, FR-03, FR-04, FR-05, FR-07, FR-08, FR-09, FR-10, FR-11, FR-12, FR-14, FR-16
(entries are written; there is no admin view), FR-17, FR-18, and the optional PDF attachment.

Cut: FR-06 (reviewer declines), FR-13 (PI withdraws), the FR-16 admin audit view.
Out of scope: FR-15 (final report upload).

## Configuration items

- Call rules: `rules-v1` (`config/call_rules.json`): minimum average 6, load limit 5, review
  period 14 days, reminder 3 days before, 5 co-investigators, 3 reviewers.
- Seed data: `seed-v1`: 25 departments, 200 researchers, 3 calls, 150 proposals.

## Known issues and limits

- No hosting target yet; the production stack is tested locally only (ADR-11).
- Availability in the week before a deadline (NFR-02) is not measured: there is no server.
- The load test ran on one developer machine and used read screens only.
- Safari is covered through the WebKit engine, not on Apple hardware; Edge has no separate run.
- No request rate limiting.
- Keycloak runs in development mode and stands in for the university's identity provider;
  Mailpit stands in for its mail server.
