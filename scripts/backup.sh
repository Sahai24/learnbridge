#!/usr/bin/env bash
# Backup LearnBridge PostgreSQL database running in Docker Compose.
# Run from the learnbridge folder: ./scripts/backup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="backups"
mkdir -p "$BACKUP_DIR"
BACKUP_FILE="$BACKUP_DIR/backup_${TIMESTAMP}.sql"
CONTAINER_TMP="/tmp/backup_${TIMESTAMP}.sql"

echo "Dumping database inside container to $CONTAINER_TMP..."
docker compose exec -T db pg_dump -U learnbridge -f "$CONTAINER_TMP" learnbridge

echo "Copying dump file from container to $BACKUP_FILE..."
docker compose cp "db:$CONTAINER_TMP" "$BACKUP_FILE"

# Clean up container temporary file
docker compose exec -T db rm -f "$CONTAINER_TMP"

if [ -s "$BACKUP_FILE" ]; then
    echo "Backup successful: $BACKUP_FILE ($(wc -c < "$BACKUP_FILE") bytes)"
else
    echo "Error: Backup file is empty or was not created." >&2
    exit 1
fi
