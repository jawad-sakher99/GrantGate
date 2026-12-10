# Backup restore record (NFR-09)

Date: 2026-12-10, local production stack. Command: `infra/backup/restore-test.sh` in the backup
container, after a fresh `backup.sh`. The dump was restored into a scratch database, compared with
the live one, and the scratch database removed.

Dump: `grantgate-20261210T181440Z.dump`

| Table | Live rows | Restored rows |
|---|---|---|
| accounts_user | 205 | 205 |
| accounts_department | 25 | 25 |
| grants_call | 11 | 11 |
| grants_proposal | 153 | 153 |
| grants_assignment | 273 | 273 |
| audit_auditentry | 811 | 811 |

View `pi_review_view` and trigger `grants_assignment_guard` present after restore: yes.

Result: **passed**.

Later the same day, after attachments were added, the runbook step that unpacks the media archive
into the `grantgate-media` volume was run against the newest archive and completed without errors.
