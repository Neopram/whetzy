#!/usr/bin/env bash
# Regression tests for db_restore.sh safety and pg_restore failure propagation.
# Uses stub executables only; no database, credentials, or real backup is required.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
mkdir -p "$TMP_DIR/bin"

BACKUP_FILE="$TMP_DIR/probe.dump"
PSQL_VERIFIED_MARKER="$TMP_DIR/psql-users-verified"
RESTORE_MARKER="$TMP_DIR/pg-restore-called"
RESTORE_ARGS="$TMP_DIR/pg-restore-args"
printf '%s\n' 'synthetic custom-format backup placeholder' > "$BACKUP_FILE"
BACKUP_HASH="$(sha256sum "$BACKUP_FILE" | cut -d ' ' -f 1)"
printf '%s  %s\n' "$BACKUP_HASH" "$(basename "$BACKUP_FILE")" > "$BACKUP_FILE.sha256"

cat > "$TMP_DIR/bin/pg_restore" <<'STUB'
#!/usr/bin/env bash
if [[ -n "${RESTORE_MARKER:-}" ]]; then : > "$RESTORE_MARKER"; fi
if [[ -n "${RESTORE_ARGS:-}" ]]; then printf '%s\n' "$*" > "$RESTORE_ARGS"; fi
printf '%s\n' 'pg_restore: warning: transaction_timeout is not supported by this server' >&2
exit "${FAKE_PG_RESTORE_EXIT:-0}"
STUB

cat > "$TMP_DIR/bin/psql" <<'STUB'
#!/usr/bin/env bash
case "$*" in
  *"FROM pg_tables"*)
    printf '%s\n' "${FAKE_TABLE_COUNT:-0}"
    ;;
  *"FROM users"*)
    if [[ -n "${PSQL_VERIFIED_MARKER:-}" ]]; then : > "$PSQL_VERIFIED_MARKER"; fi
    ;;
esac
exit 0
STUB

chmod +x "$TMP_DIR/bin/pg_restore" "$TMP_DIR/bin/psql"
export PATH="$TMP_DIR/bin:$PATH"
export DB_HOST=127.0.0.1 DB_PORT=5432 DB_USER=test DB_NAME=source_db
export RESTORE_MARKER RESTORE_ARGS PSQL_VERIFIED_MARKER

# Successful restore: sidecar verifies, target is empty, single transaction is used,
# the harmless compatibility warning is filtered, and users verification runs.
FAKE_PG_RESTORE_EXIT=0 FAKE_TABLE_COUNT=0 \
  "$SCRIPT_DIR/db_restore.sh" "$BACKUP_FILE" restore_success >/dev/null 2>&1
[[ -f "$RESTORE_MARKER" ]] || { echo "FAIL: pg_restore was not called" >&2; exit 1; }
[[ -f "$PSQL_VERIFIED_MARKER" ]] || { echo "FAIL: users verification did not run after success" >&2; exit 1; }
grep -q -- '--single-transaction' "$RESTORE_ARGS" || { echo "FAIL: restore was not transactional" >&2; exit 1; }
grep -q -- '--exit-on-error' "$RESTORE_ARGS" || { echo "FAIL: restore does not stop on SQL errors" >&2; exit 1; }

# Failed restore: original pg_restore exit status propagates and users verification is skipped.
rm -f "$PSQL_VERIFIED_MARKER" "$RESTORE_MARKER"
set +e
FAKE_PG_RESTORE_EXIT=2 FAKE_TABLE_COUNT=0 \
  "$SCRIPT_DIR/db_restore.sh" "$BACKUP_FILE" restore_failure >/dev/null 2>&1
STATUS=$?
set -e
[[ "$STATUS" -eq 2 ]] || { echo "FAIL: expected pg_restore exit 2, got $STATUS" >&2; exit 1; }
[[ -f "$RESTORE_MARKER" ]] || { echo "FAIL: pg_restore was not invoked for failure case" >&2; exit 1; }
[[ ! -e "$PSQL_VERIFIED_MARKER" ]] || { echo "FAIL: users verification ran after failed restore" >&2; exit 1; }

# A non-empty target must be rejected before pg_restore starts.
rm -f "$RESTORE_MARKER" "$PSQL_VERIFIED_MARKER"
set +e
FAKE_PG_RESTORE_EXIT=0 FAKE_TABLE_COUNT=1 \
  "$SCRIPT_DIR/db_restore.sh" "$BACKUP_FILE" restore_nonempty >/dev/null 2>&1
STATUS=$?
set -e
[[ "$STATUS" -ne 0 ]] || { echo "FAIL: non-empty target was accepted" >&2; exit 1; }
[[ ! -e "$RESTORE_MARKER" ]] || { echo "FAIL: pg_restore ran against non-empty target" >&2; exit 1; }

# The source database cannot also be used as the restore target.
set +e
FAKE_PG_RESTORE_EXIT=0 FAKE_TABLE_COUNT=0 \
  "$SCRIPT_DIR/db_restore.sh" "$BACKUP_FILE" source_db >/dev/null 2>&1
STATUS=$?
set -e
[[ "$STATUS" -ne 0 ]] || { echo "FAIL: source database was accepted as restore target" >&2; exit 1; }

# A checksum mismatch must fail before connecting to or mutating the target.
printf '%s  %s\n' '0000000000000000000000000000000000000000000000000000000000000000' \
  "$(basename "$BACKUP_FILE")" > "$BACKUP_FILE.sha256"
rm -f "$RESTORE_MARKER" "$PSQL_VERIFIED_MARKER"
set +e
FAKE_PG_RESTORE_EXIT=0 FAKE_TABLE_COUNT=0 \
  "$SCRIPT_DIR/db_restore.sh" "$BACKUP_FILE" bad_checksum >/dev/null 2>&1
STATUS=$?
set -e
[[ "$STATUS" -ne 0 ]] || { echo "FAIL: invalid backup checksum was accepted" >&2; exit 1; }
[[ ! -e "$RESTORE_MARKER" ]] || { echo "FAIL: pg_restore ran after checksum mismatch" >&2; exit 1; }
[[ ! -e "$PSQL_VERIFIED_MARKER" ]] || { echo "FAIL: target DB was queried after checksum mismatch" >&2; exit 1; }

echo "PASS: restore checksum, empty-target, distinct-target, atomic failure, and exit-status contracts are authored"
