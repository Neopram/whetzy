#!/usr/bin/env bash
# db_restore.sh — Restore a PostgreSQL custom-format backup to an existing empty database.
#
# Usage:
#   ./scripts/db_restore.sh <backup_file> <target_db>
#
# Environment variables:
#   DB_HOST       default: localhost
#   DB_PORT       default: 5433
#   DB_USER       default: neurium
#   DB_NAME       source database name; default: neurium
#   PGPASSWORD    required unless a .pgpass file is configured
#
# The target database must exist, differ from DB_NAME, and contain no user objects.
# When a SHA-256 sidecar exists it is verified before pg_restore. Legacy dumps
# without a sidecar are accepted with an explicit warning.
set -euo pipefail

BACKUP_FILE="${1:?Usage: db_restore.sh <backup_file> <target_db>}"
TARGET_DB="${2:?Usage: db_restore.sh <backup_file> <target_db>}"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5433}"
DB_USER="${DB_USER:-neurium}"
SOURCE_DB="${DB_NAME:-neurium}"
CHECKSUM_FILE="${BACKUP_FILE}.sha256"

if [[ "$TARGET_DB" == "$SOURCE_DB" ]]; then
  echo "[restore] ERROR: target database must differ from source DB_NAME ($SOURCE_DB)" >&2
  exit 1
fi

if [[ ! -f "$BACKUP_FILE" ]]; then
  echo "[restore] ERROR: backup file not found: $BACKUP_FILE" >&2
  exit 1
fi

if [[ -f "$CHECKSUM_FILE" ]]; then
  CHECKSUM_DIR="$(dirname "$CHECKSUM_FILE")"
  CHECKSUM_BASE="$(basename "$CHECKSUM_FILE")"
  if ! (cd "$CHECKSUM_DIR" && sha256sum --check --status "$CHECKSUM_BASE"); then
    echo "[restore] ERROR: backup SHA-256 verification failed: $CHECKSUM_FILE" >&2
    exit 1
  fi
else
  echo "[restore] WARNING: no SHA-256 sidecar found; accepting legacy backup without integrity metadata" >&2
fi

# Fail closed: never layer a restore onto an existing schema or data set.
TABLE_COUNT="$(psql \
  --host="$DB_HOST" \
  --port="$DB_PORT" \
  --username="$DB_USER" \
  --dbname="$TARGET_DB" \
  --no-password \
  --set=ON_ERROR_STOP=1 \
  --tuples-only \
  --no-align \
  --command="SELECT
    (SELECT COUNT(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
      WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%')
    + (SELECT COUNT(*) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
      WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%')
    + (SELECT COUNT(*) FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace
      WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%')
    + (SELECT COUNT(*) FROM pg_namespace
      WHERE nspname NOT IN ('pg_catalog', 'information_schema', 'public') AND nspname NOT LIKE 'pg_toast%');")"
TABLE_COUNT="$(printf '%s' "$TABLE_COUNT" | tr -d '[:space:]')"
if [[ ! "$TABLE_COUNT" =~ ^[0-9]+$ || "$TABLE_COUNT" != "0" ]]; then
  echo "[restore] ERROR: target database must be empty (user_object_count=${TABLE_COUNT:-invalid})" >&2
  exit 1
fi

echo "[restore] Restoring $BACKUP_FILE → $TARGET_DB on $DB_HOST:$DB_PORT"

# pg_dump from a newer client (e.g. pg17 tools against pg16 server) may emit
# SET transaction_timeout which pg16 does not recognize. Filter only that warning
# while preserving pg_restore's original status. One transaction prevents a
# failed restore from leaving a partially restored schema/data set.
set +e
pg_restore \
  --host="$DB_HOST" \
  --port="$DB_PORT" \
  --username="$DB_USER" \
  --dbname="$TARGET_DB" \
  --no-acl \
  --no-owner \
  --exit-on-error \
  --single-transaction \
  "$BACKUP_FILE" 2>&1 | sed '/transaction_timeout/d' >&2
RESTORE_STATUS=${PIPESTATUS[0]}
set -e

if [[ "$RESTORE_STATUS" -ne 0 ]]; then
  echo "[restore] ERROR: pg_restore failed with exit code $RESTORE_STATUS" >&2
  exit "$RESTORE_STATUS"
fi

# Verify the restored application table exists and is queryable.
psql \
  --host="$DB_HOST" \
  --port="$DB_PORT" \
  --username="$DB_USER" \
  --dbname="$TARGET_DB" \
  --no-password \
  --set=ON_ERROR_STOP=1 \
  --command="SELECT COUNT(*) FROM users;" >/dev/null

echo "[restore] Done — $TARGET_DB restored successfully."
