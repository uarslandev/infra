#!/usr/bin/env bash
# Consistent, encrypted offsite backup of APEX (PocketBase) and FORGE (Postgres) to Google Drive via restic + rclone.
set -euo pipefail

if [ ! -f /root/.config/rclone/rclone.conf ]; then
  echo "rclone not configured yet (/root/.config/rclone/rclone.conf missing); run 'sudo rclone config' to add remote '${CLOUD_BACKUP_RCLONE_REMOTE:-gdrive}'." >&2
  exit 1
fi

STAGING=$(mktemp -d /var/backups/cloud-staging.XXXXXX)
trap 'rm -rf "$STAGING"' EXIT
chmod 700 "$STAGING"

# 1. APEX: consistent SQLite online backup + uploaded files
if [ -d /srv/apex/pb_data ]; then
  mkdir -p "$STAGING/apex"
  if [ -f /srv/apex/pb_data/data.db ]; then
    sqlite3 /srv/apex/pb_data/data.db ".timeout 10000" ".backup '$STAGING/apex/data.db'"
  fi
  if [ -f /srv/apex/pb_data/auxiliary.db ]; then
    sqlite3 /srv/apex/pb_data/auxiliary.db ".timeout 10000" ".backup '$STAGING/apex/auxiliary.db'"
  fi
  if [ -d /srv/apex/pb_data/storage ]; then
    cp -a /srv/apex/pb_data/storage "$STAGING/apex/storage"
  fi
fi

# 2. FORGE: consistent Postgres SQL dump
if docker ps --format '{{.Names}}' | grep -qx 'forge-db'; then
  mkdir -p "$STAGING/forge"
  docker exec forge-db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > "$STAGING/forge/forge.sql"
fi

# Initialize restic repository on first run
if ! restic snapshots >/dev/null 2>&1; then
  restic init
fi

restic backup "$STAGING" --tag cloud-apps --host batcave
restic forget \
  --keep-daily "${CLOUD_BACKUP_KEEP_DAILY:-7}" \
  --keep-weekly "${CLOUD_BACKUP_KEEP_WEEKLY:-4}" \
  --keep-monthly "${CLOUD_BACKUP_KEEP_MONTHLY:-6}" \
  --prune
