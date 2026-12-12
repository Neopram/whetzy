#!/usr/bin/env bash
# Regression tests for db_backup.sh atomic publication and integrity metadata.
# Stubs pg_dump and pg_restore; no database or real backup is required.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "\${BASH_SOURCE[0]}")" && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
mkdir -p "$TMP_DIR/bin" "$TMP_DIR/out"

cat > "$TMP_DIR/bin/pg_dump" <<'STUB'
#!/usr/bin/env bash
OUTPUT=""
for argument in "$@"; do
  case "$argument" in
    --file=*) OUTPUT="\${argument#--file=}" ;;
  esac
done
[[ -n "$OUTPUT" ]] || { echo "missing --file" >&2; exit 90; }
printf '%s\n' 'synthetic archive body' > "$OUTPUT"
exit "\${FAKE_PG_DUMP_EXIT:-0}"
STUB

cat > "$TMP_DIR/bin/pg_restore" <<'STUB'
#!/usr/bin/env bash
[[ "$1" == "--list" ]] || { echo "unexpected pg_restore invocation" >&2; exit 91; }
exit "\${FAKE_PG_RESTORE_LIST_EXIT:-0}"
STUB

chmod +x "$TMP_DIR/bin/pg_dump" "$TMP_DIR/bin/pg_restore"
export PATH="$TMP_DIR/bin:$PATH"
export DB_HOST=127.0.0.1 DB_PORT=5433 DB_USER=test DB_NAME=source_db

# Successful backup publishes both archive and matching SHA-256 sidecar.
SUCCESS="$TMP_DIR/out/success.dump"
FAKE_PG_DUMP_EXIT=0 FAKE_PG_RESTORE_LIST_EXIT=0 \
  "$SCRIPT_DIR/db_backup.sh" "$SUCCESS" >/dev/null
[[ -f "$SUCCESS" ]] || { echo "FAIL: completed backup was not published" >&2; exit 1; }
[[ -f "$SUCCESS.sha256" ]] || { echo "FAIL: checksum sidecar was not published" >&2; exit 1; }
(
  cd "$(dirname "$SUCCESS")"
  sha256sum --check --status "$(basename "$SUCCESS").sha256"
) || { echo "FAIL: published SHA-256 does not match archive" >&2; exit 1; }
[[ "$(stat -c '%a' "$SUCCESS")" == "600" ]] || { echo "FAIL: backup permissions are not owner-only" >&2; exit 1; }

# A pg_dump failure must never publish a partial archive or checksum.
DUMP_FAILURE="$TMP_DIR/out/dump-failure.dump"
set +e
FAKE_PG_DUMP_EXIT=7 FAKE_PG_RESTORE_LIST_EXIT=0 \
  "$SCRIPT_DIR/db_backup.sh" "$DUMP_FAILURE" >/dev/null 2>&1
STATUS=$?
set -e
[[ "$STATUS" -eq 7 ]] || { echo "FAIL: expected pg_dump exit 7, got $STATUS" >&2; exit 1; }
[[ ! -e "$DUMP_FAILURE" && ! -e "$DUMP_FAILURE.sha256" ]] || {
  echo "FAIL: partial backup was published after pg_dump failure" >&2; exit 1;
}
[[ -z "$(find "$TMP_DIR/out" -maxdepth 1 -name 'dump-failure.dump.tmp.*' -print -quit)" ]] || {
  echo "FAIL: temporary pg_dump output was not cleaned" >&2; exit 1;
}

# A structurally invalid custom-format archive must not be published either.
LIST_FAILURE="$TMP_DIR/out/list-failure.dump"
set +e
FAKE_PG_DUMP_EXIT=0 FAKE_PG_RESTORE_LIST_EXIT=8 \
  "$SCRIPT_DIR/db_backup.sh" "$LIST_FAILURE" >/dev/null 2>&1
STATUS=$?
set -e
[[ "$STATUS" -eq 8 ]] || { echo "FAIL: expected pg_restore --list exit 8, got $STATUS" >&2; exit 1; }
[[ ! -e "$LIST_FAILURE" && ! -e "$LIST_FAILURE.sha256" ]] || {
  echo "FAIL: invalid archive was published" >&2; exit 1;
}

# Existing backups and sidecars are never silently overwritten.
printf '%s\n' 'preserve existing archive' > "$TMP_DIR/out/existing.dump"
printf '%s\n' 'preserve existing checksum' > "$TMP_DIR/out/existing.dump.sha256"
set +e
FAKE_PG_DUMP_EXIT=0 FAKE_PG_RESTORE_LIST_EXIT=0 \
  "$SCRIPT_DIR/db_backup.sh" "$TMP_DIR/out/existing.dump" >/dev/null 2>&1
STATUS=$?
set -e
[[ "$STATUS" -ne 0 ]] || { echo "FAIL: existing backup was overwritten" >&2; exit 1; }
grep -q 'preserve existing archive' "$TMP_DIR/out/existing.dump" || {
  echo "FAIL: existing backup content changed" >&2; exit 1;
}

echo "PASS: atomic backup, SHA-256, owner-only permissions and no-overwrite contracts are authored"
