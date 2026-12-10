#!/bin/bash
# Restore the newest dump into a scratch database and compare it with the live one.
set -euo pipefail
scratch=grantgate_restore_test
latest=$(ls -1t /backups/grantgate-*.dump | head -1)
dropdb --if-exists "$scratch"
createdb "$scratch"
trap 'dropdb --if-exists "$scratch"' EXIT
pg_restore --exit-on-error --dbname="$scratch" "$latest"

status=0
for table in accounts_user accounts_department grants_call grants_proposal grants_assignment audit_auditentry; do
  live=$(psql -tAc "SELECT count(*) FROM $table")
  restored=$(psql -d "$scratch" -tAc "SELECT count(*) FROM $table")
  echo "$table live=$live restored=$restored"
  [ "$live" = "$restored" ] || status=1
done
# The view and the guard trigger must come back too.
objects=$(psql -d "$scratch" -tAc "SELECT (SELECT count(*) FROM pg_views WHERE viewname='pi_review_view') + (SELECT count(*) FROM pg_trigger WHERE tgname='grants_assignment_guard')")
echo "view and trigger present: $objects of 2"
[ "$objects" = 2 ] || status=1
echo "dump: $latest"
[ $status = 0 ] && echo "RESTORE TEST PASSED" || echo "RESTORE TEST FAILED"
exit $status
