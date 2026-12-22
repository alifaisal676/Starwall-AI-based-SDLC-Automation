#!/usr/bin/env bash
# Daily backup on the VM: dump both databases and copy them to the Cloud Storage bucket.
# Installed as a cron job by the VM guide (docs/VM-DEPLOYMENT.md), e.g. every weekday at 19:00.
# Usage: ./deploy/backup.sh gs://starwall-sdlc-backups
set -euo pipefail
cd "$(dirname "$0")/.."
BUCKET="${1:?usage: backup.sh gs://bucket-name}"
STAMP=$(date +%Y%m%d-%H%M)
USER_DB=$(grep -E '^POSTGRES_USER=' .env | cut -d= -f2- | sed 's/[[:space:]]*#.*//' | tr -d '"'"'"' ')
mkdir -p backups
for db in sdlc n8n; do
  docker compose exec -T postgres pg_dump -U "$USER_DB" -d "$db" -Fc > "backups/$db-$STAMP.dump"
done
gcloud storage cp backups/*-"$STAMP".dump "$BUCKET/$STAMP/"
find backups -name '*.dump' -mtime +7 -delete   # keep one week on the VM; the bucket keeps 30 days
echo "Backup $STAMP copied to $BUCKET/$STAMP/"
