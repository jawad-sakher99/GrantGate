# Decisions

ADR-01 to ADR-09 are in the Project Management Plan.

## ADR-10: Users exist in GrantGate before they sign in

Sign-in never creates a user. The seed command (later also an administrator import) creates
users with their role and department. The first sign-in matches a verified e-mail address and
binds the provider's subject identifier; after that only the subject is used.

Reason: roles and departments drive the conflict-of-interest rule, so they must not come from
whoever can create an account at the provider.

## Working assumptions (to be confirmed)

- Merit, feasibility and impact weigh equally in the average.
- When eligible proposals exceed the fund: highest average first, then earlier submission.
- Only the PI's department and the co-investigators themselves are conflicted.
- A deadline closes at the end of that day, Asia/Amman time.
- Any researcher can be a reviewer.
- A decision is rejected while a proposal of the call is still under review.
- Proposals still submitted or returned at the deadline are not decided.

## ADR-07 spike result

Sign-in through Keycloak works end to end (sign in, /api/me, sign out) with the officer, dean,
administrator and researcher test users. The fixed-user fallback is not needed.

## Sprint 1 assumptions (to be confirmed)

- Co-investigators must be users with the researcher role.
- The optional PDF attachment (up to 5 MB) can be added or replaced by the PI only before the
  proposal is accepted and while the call is open, so reviewers all see the same file.

## Seed data (seed-v1)

- Three calls and 150 proposals. `awarded` and `declined` appear once the dean decides the
  "ready to decide" call, because only a decision can produce them.
- Three scores of 1 to 10 from three reviewers cannot average exactly 5.9; the closest case,
  5.89, is seeded next to an exact 6.0.

## Overdue reviews

The research officer may remove an overdue assignment and assign another reviewer, who gets a
full new review period. Without this, one missed review would block the proposal, and with it
the decision of the whole call. The same reviewer cannot be assigned to that proposal again.

## Decision and review behaviour

- The suggested awards go down the ranking and skip a proposal that no longer fits, so a
  smaller one further down may still be funded.
- The dean may replace any suggested amount; 0 declines.
- Importing departments does not change assignments that already exist.
- Review is single-blind: an assigned reviewer can see who wrote the proposal.

## ADR-11: No hosting target yet

The production stack is built and tested locally (HTTPS through Caddy, gunicorn, nightly
backups, a restore test). The CI deploy job only prints a message. NFR-02 (uptime in the week
before a deadline) can be measured only once there is a server.
