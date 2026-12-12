#!/usr/bin/env bash
# db_restore_test.sh — Local-only smoke-test of PostgreSQL backup → restore.
#
# SAFETY: this script creates and drops databases. It refuses non-loopback hosts,
# non-local DB ports, and missing explicit disposable-target acknowledgement.
#
# Usage:
#   WHETZY_RESTORE_TEST_ACK=DISPOSABLE_ONLY PGPASSWORD=<pass> ./scripts/db_restore_test.sh
#   WHETZY_RESTORE_TEST_ACK=DISPOSABLE_ONLY PGPASSWORD=<pass> ./scripts/db_restore_test.sh backups/sample.dump
#
# Compares core table counts and proves a truncated dump fails atomically.
# It does not claim row checksums or full application-invariant equivalence.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5433}"
DB_USER="${DB_USER:-neurium}"
DB_NAME="${DB_NAME:-neurium}"

if [[ "${WHETZY_RESTORE_TEST_ACK:-}" != "DISPOSABLE_ONLY" ]]; then
  echo "[test] ERROR: set WHETZY_RESTORE_TEST_ACK=DISPOSABLE_ONLY to confirm a disposable local target" >&2
  exit 2
fi
case "$DB_HOST" in
  localhost|127.0.0.1|::1) ;;
  *)
    echo "[test] ERROR: restore smoke is local-only; DB_HOST must be loopback" >&2
    exit 2
    ;;
esac
if [[ "$DB_PORT" != "5433" ]]; then
  echo "[test] ERROR: restore smoke requires the local disposable PostgreSQL port 5433" >&2
  exit 2
fi

TEMP_DB="whetzy_restore_test_$$"
TRUNC_DB="whetzy_trunc_test_$$"
TRUNC_FILE="/tmp/whetzy_truncated_$$.dump"
BACKUP_FILE="${1:-}"
CREATED_BACKUP=false

PSQL() {
  local sql="$1"
  local database="${2:-$DB_NAME}"
  psql \
    --host="$DB_HOST" \
    --port="$DB_PORT" \
    --username="$DB_USER" \
    --dbname="$database" \
    --no-password \
    --set=ON_ERROR_STOP=1 \
    --tuples-only \
    --no-align \
    --command="$sql"
}

cleanup() {
  echo
  echo "[test] Cleaning up ephemeral databases"
  PSQL "DROP DATABASE IF EXISTS $TRUNC_DB;" postgres >/dev/null 2>&1 || true
  PSQL "DROP DATABASE IF EXISTS $TEMP_DB;" postgres >/dev/null 2>&1 || true
  rm -f "$TRUNC_FILE"
  if [[ "$CREATED_BACKUP" == "true" && -f "$BACKUP_FILE" ]]; then
    rm -f "$BACKUP_FILE" "$BACKUP_FILE.sha256"
    echo "[test] Removed temporary backup and checksum"
  fi
}
trap cleanup EXIT

# ── Step 1: take a fresh backup if none was provided ────────────────────────
if [[ -z "$BACKUP_FILE" ]]; then
  BACKUP_FILE="/tmp/whetzy_restore_test_$$.dump"
  CREATED_BACKUP=true
  echo "[test] Taking fresh backup from local DB $DB_NAME …"
  "$SCRIPT_DIR/db_backup.sh" "$BACKUP_FILE"
else
  echo "[test] Using provided backup: $BACKUP_FILE"
  [[ -f "$BACKUP_FILE" ]] || { echo "[test] ERROR: backup file not found" >&2; exit 1; }
fi

# ── Step 2: create the ephemeral restore DB ─────────────────────────────────
echo "[test] Creating ephemeral database: $TEMP_DB"
PSQL "CREATE DATABASE $TEMP_DB;" postgres

# ── Step 3: restore ─────────────────────────────────────────────────────────
echo "[test] Restoring into $TEMP_DB …"
"$SCRIPT_DIR/db_restore.sh" "$BACKUP_FILE" "$TEMP_DB"

# ── Step 4: verify core tables and row parity ────────────────────────────────
echo "[test] Verifying core table row counts …"
TABLES=(users questions tracks modules skills study_sessions)
PASS=true

for TABLE in "${TABLES[@]}"; do
  SRC_COUNT="$(PSQL "SELECT COUNT(*) FROM $TABLE;" "$DB_NAME" | tr -d '[:space:]')"
  DST_COUNT="$(PSQL "SELECT COUNT(*) FROM $TABLE;" "$TEMP_DB" | tr -d '[:space:]')"
  if [[ "$SRC_COUNT" == "$DST_COUNT" ]]; then
    echo "[test]   OK $TABLE: $SRC_COUNT rows"
  else
    echo "[test]   FAIL $TABLE: source=$SRC_COUNT, restored=$DST_COUNT"
    PASS=false
  fi
done

if [[ "$PASS" != "true" ]]; then
  echo "[test] ERROR: restored core table row counts differ" >&2
  exit 1
fi
echo "[test] Core table row counts match."

# ── Step 5: truncated dump must fail without leaving a partial schema ───────
echo "[test] Verifying truncated dump rejection and atomic rollback …"
head -c 512 "$BACKUP_FILE" > "$TRUNC_FILE"
PSQL "CREATE DATABASE $TRUNC_DB;" postgres

TRUNC_STATUS=0
"$SCRIPT_DIR/db_restore.sh" "$TRUNC_FILE" "$TRUNC_DB" >/dev/null 2>&1 || TRUNC_STATUS=$?
if [[ "$TRUNC_STATUS" -eq 0 ]]; then
  echo "[test] ERROR: truncated dump was accepted" >&2
  exit 1
fi

TRUNC_OBJECT_COUNT="$(PSQL "SELECT
  (SELECT COUNT(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%')
  + (SELECT COUNT(*) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%')
  + (SELECT COUNT(*) FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace
    WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%')
  + (SELECT COUNT(*) FROM pg_namespace
    WHERE nspname NOT IN ('pg_catalog', 'information_schema', 'public') AND nspname NOT LIKE 'pg_toast%');" "$TRUNC_DB" | tr -d '[:space:]')
if [[ "$TRUNC_OBJECT_COUNT" != "0" ]]; then
  echo "[test] ERROR: failed restore left user objects behind (count=$TRUNC_OBJECT_COUNT)" >&2
  exit 1
fi
echo "[test] Truncated dump rejected; target schema remains empty."

# ── Step 6: log the historical drill record ─────────────────────────────────
LOG_FILE="$SCRIPT_DIR/../docs/restore_log.md"
if [[ ! -f "$LOG_FILE" ]]; then
  echo "# Restore drill log" > "$LOG_FILE"
  echo "" >> "$LOG_FILE"
  echo "| Date | Tables OK | Truncated rejected | Notes |" >> "$LOG_FILE"
  echo "|------|-----------|-------------------|-------|" >> "$LOG_FILE"
fi
echo "| $(date -u '+%Y-%m-%d') | ${#TABLES[@]}/${#TABLES[@]} | yes | local disposable smoke; SHA-256 verified when sidecar present |" >> "$LOG_FILE"
echo "[test] Logged to docs/restore_log.md"
