#!/bin/bash
# A backup at start and then every 24 hours. A failure is logged and tried again in an hour.
while true; do
  if bash /scripts/backup.sh; then sleep 86400; else echo "backup FAILED" >&2; sleep 3600; fi
done
