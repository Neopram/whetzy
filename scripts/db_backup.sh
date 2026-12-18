#!/usr/bin/env bash
# db_backup.sh — Create a compressed, checksummed PostgreSQL backup.
#
# Usage:
#   ./scripts/db_backup.sh [output_file]
#
# Environment variables:
#   DB_HOST     default: localhost
#   DB_PORT     default: 5433 (local Docker); set 5432 only for an explicitly
#               approved manual Railway tunnel backup
#   DB_USER     default: neurium
#   DB_NAME     default: neurium
#   PGPASSWORD  required (set it or use a .pgpass file)
#
# The archive is written to a same-directory temporary file, validated with
# pg_restore --list, hashed, then published with no-overwrite hard links.
set -euo pipefail
umask 077

DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5433}"
DB_USER="${DB_USER:-neurium}"
DB_NAME="${DB_NAME:-neurium}"

TIMESTAMP=$(date -u +%Y%m%d_%H%M%S)
DEFAULT_OUT="backups/${DB_NAME}_${TIMESTAMP}.dump"
OUTPUT="${1:-$DEFAULT_OUT}"
OUTPUT_DIR="$(dirname "$OUTPUT")"
OUTPUT_BASE="$(basename "$OUTPUT")"
CHECKSUM_OUTPUT="${OUTPUT}.sha256"

mkdir -p "$OUTPUT_DIR"

if [[ -e "$OUTPUT" || -L "$OUTPUT" || -e "$CHECKSUM_OUTPUT" || -L "$CHECKSUM_OUTPUT" ]]; then
  echo "[backup] ERROR: refusing to overwrite an existing backup or checksum: $OUTPUT" >&2
  exit 1
fi

TEMP_OUTPUT="$(mktemp "${OUTPUT}.tmp.XXXXXX")"
TEMP_CHECKSUM="$(mktemp "${CHECKSUM_OUTPUT}.tmp.XXXXXX")"
PUBLISHED_ARCHIVE=false
PUBLISHED_CHECKSUM=false
PUBLISHED=false

cleanup() {
  rm -f "$TEMP_OUTPUT" "$TEMP_CHECKSUM"
  if [[ "$PUBLISHED_ARCHIVE" == "true" && "$PUBLISHED" != "true" ]]; then
    rm -f "$OUTPUT"
  fi
  if [[ "$PUBLISHED_CHECKSUM" == "true" && "$PUBLISHED" != "true" ]]; then
    rm -f "$CHECKSUM_OUTPUT"
  fi
}
trap cleanup EXIT

echo "[backup] Dumping $DB_NAME from $DB_HOST:$DB_PORT → $OUTPUT"
pg_dump \
  --host="$DB_HOST" \
  --port="$DB_PORT" \
  --username="$DB_USER" \
  --dbname="$DB_NAME" \
  --format=custom \
  --compress=9 \
  --no-acl \
  --no-owner \
  --file="$TEMP_OUTPUT"

# Read the archive table of contents before making it visible as a completed backup.
pg_restore --list "$TEMP_OUTPUT" >/dev/null

HASH="$(sha256sum "$TEMP_OUTPUT" | cut -d ' ' -f 1)"
printf '%s  %s\n' "$HASH" "$OUTPUT_BASE" > "$TEMP_CHECKSUM"

# Both hard links stay on the output filesystem; an incomplete dump is never
# published as a successful backup.
# Publish the checksum first: a consumer can never observe the archive without
# its integrity sidecar. Before the archive link appears, restores still fail
# closed because the backup file itself is absent.
ln -- "$TEMP_CHECKSUM" "$CHECKSUM_OUTPUT"
PUBLISHED_CHECKSUM=true
ln -- "$TEMP_OUTPUT" "$OUTPUT"
PUBLISHED_ARCHIVE=true
rm -f "$TEMP_OUTPUT" "$TEMP_CHECKSUM"
PUBLISHED=true
trap - EXIT

SIZE="$(du -sh "$OUTPUT" | cut -f1)"
echo "[backup] Done — $OUTPUT ($SIZE)"
echo "[backup] SHA-256 sidecar — $CHECKSUM_OUTPUT"
