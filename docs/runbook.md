# Runbook

All commands run in a terminal at the repository root. Below, `prod` stands for
`docker compose -f docker-compose.yml -f infra/docker-compose.prod.yml`.

## Start the production stack

1. Fill in `.env` (see `.env.example`). Use long random secrets.
2. `prod up -d --build`
3. Open the `PUBLIC_URL` (local default `https://localhost:18443`). With `TLS=internal` the
   browser warns about the local certificate.

For a real host: set `SITE_ADDRESS` and `PUBLIC_URL` to its name, `TLS` to an e-mail address,
publish port 443 on all interfaces in `infra/docker-compose.prod.yml`, and point
`OIDC_ISSUER` and the client settings at the university's identity provider and SMTP server.
The bundled Keycloak and Mailpit are test stand-ins.

To go back to development: `docker compose up -d --build --remove-orphans`.

## Backups

The `backup` container writes a dump at start and every 24 hours to the `grantgate-backups`
volume and keeps 14 days. Check with `prod logs backup`.

- Back up now: `prod exec backup bash /scripts/backup.sh`
- Test a restore: `prod exec backup bash /scripts/restore-test.sh`

### Restore after data loss

This replaces the live data. Stop the writers first.

1. `prod stop api scheduler`
2. `prod exec backup bash -c 'ls -1t /backups'` and pick a dump.
3. `prod exec backup bash -c 'pg_restore --clean --if-exists --exit-on-error -d grantgate /backups/<file>'`
4. Restore the attached files from the archive with the same time stamp:
   `prod run --rm -v grantgate-media:/restore backup tar -xzf /backups/<file>.media.tar.gz -C /restore`
5. `prod start api scheduler`

## Routine tasks

| Task | Command |
|---|---|
| Run the reminder job once | `prod exec api python manage.py run_reminders --once` |
| Import departments | `prod exec api python manage.py import_departments <file.csv>` |
| Logs | `prod logs api scheduler proxy` |

## Changing the call rules

`config/call_rules.json` is a controlled item: raise a change request, edit the values and
`version`, update the affected tests, then rebuild. Calls already open keep their own copy.
