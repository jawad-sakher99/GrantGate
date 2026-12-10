# GrantGate

Runs a university's internal research-grant call, from proposal submission to award.

**New here? Read the [project guide](docs/GUIDE.md).** Also: [demo script](docs/demo.md),
[runbook](docs/runbook.md), [release notes](docs/release-notes-v1.0.0.md).

## Run it

Requires Docker Desktop. All commands run in a terminal at the repository root.

1. Copy `.env.example` to `.env` and fill in the empty values.
2. `docker compose up -d --build`
3. `docker compose exec api python manage.py seed` (departments, users, 3 calls, 150 proposals)
4. Open http://localhost:15173 and sign in.

| Service | Address |
|---|---|
| Web | http://localhost:15173 |
| API | http://localhost:18000/api/ |
| Keycloak | http://localhost:18080 |
| Mailpit | http://localhost:18025 |

## Test users

`officer1` to `officer3`, `dean1`, `admin1`, `researcher001` to `researcher200`. The password is the
`SEED_PASSWORD` from your `.env`. Local development only.

## Checks

```bash
docker compose exec api pytest --cov
docker compose exec api ruff check .
docker compose exec api black --check .
docker compose exec web npm test
docker compose exec web npm run lint
```

End-to-end tests run on the machine itself (Node 22), with the stack up and seeded:

```bash
cd e2e && npm ci && npx playwright install chromium firefox webkit && npx playwright test
```

The realm file is imported only when the Keycloak container is created. After changing it or the
related `.env` values, run `docker compose up -d --force-recreate oidc`.
