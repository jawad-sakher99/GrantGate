#!/bin/bash
# One compressed dump into /backups; dumps older than 14 days are removed.
set -euo pipefail
file="/backups/grantgate-$(date -u +%Y%m%dT%H%M%SZ).dump"
pg_dump --format=custom --file="$file.part"
mv "$file.part" "$file"
find /backups -name 'grantgate-*.dump' -mtime +14 -delete
echo "backup written: $file"
