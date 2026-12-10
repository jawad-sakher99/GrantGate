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
- The optional PDF attachment of a proposal is not built yet.
