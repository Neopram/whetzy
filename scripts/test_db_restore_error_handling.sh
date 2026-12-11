#!/usr/bin/env bash
# Regression test for db_restore.sh: pg_restore failures must never be swallowed.
# Uses stub executables; no database, credentials, or real backup is required.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
mkdir -p "$TMP_DIR/bin"
BACKUP_FILE="$TMP_DIR/probe.dump"
SUCCESS_MARKER="$TMP_DIR/psql-called"
touch "$BACKUP_FILE"

cat > "$TMP_DIR/bin/pg_restore" <<'STUB'
#!/usr/bin/env bash
printf '%s\n' 'pg_restore: warning: transaction_timeout is not supported by this server' >&2
exit "${FAKE_PG_RESTORE_EXIT:-0}"
STUB

cat > "$TMP_DIR/bin/psql" <<'STUB'
#!/usr/bin/env bash
if [[ -n "${PSQL_MARKER:-}" ]]; then
  : > "$PSQL_MARKER"
fi
exit 0
STUB

chmod +x "$TMP_DIR/bin/pg_restore" "$TMP_DIR/bin/psql"
export PATH="$TMP_DIR/bin:$PATH"
export DB_HOST=127.0.0.1 DB_PORT=5432 DB_USER=test DB_NAME=test PGPASSWORD=test

# Successful restore: harmless compatibility warning is filtered and psql verification runs.
FAKE_PG_RESTORE_EXIT=0 PSQL_MARKER="$SUCCESS_MARKER" \
  "$SCRIPT_DIR/db_restore.sh" "$BACKUP_FILE" restore_success >/dev/null
[[ -f "$SUCCESS_MARKER" ]] || { echo "FAIL: psql verification did not run after success" >&2; exit 1; }

# Failed restore: original pg_restore exit status propagates and psql is never called.
rm -f "$SUCCESS_MARKER"
set +e
FAKE_PG_RESTORE_EXIT=2 PSQL_MARKER="$SUCCESS_MARKER" \
  "$SCRIPT_DIR/db_restore.sh" "$BACKUP_FILE" restore_failure >/dev/null 2>&1
STATUS=$?
set -e
[[ "$STATUS" -eq 2 ]] || { echo "FAIL: expected pg_restore exit 2, got $STATUS" >&2; exit 1; }
[[ ! -e "$SUCCESS_MARKER" ]] || { echo "FAIL: psql verification ran after failed restore" >&2; exit 1; }

echo "PASS: db_restore.sh preserves pg_restore failure status"
