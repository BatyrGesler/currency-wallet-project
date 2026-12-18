#!/bin/bash
# Резервная копия базы currency_app в ~/backups; старше 8 недель удаляются
set -euo pipefail

cd "$(dirname "$0")/.."
export PGPASSWORD="$(python3 -c 'import json; print(json.load(open("config.json"))["db"]["password"])')"

BACKUP_DIR="$HOME/backups/currency_app"
mkdir -p "$BACKUP_DIR"

FILE="$BACKUP_DIR/currency_app_$(date +%Y-%m-%d_%H%M).dump"
pg_dump -h localhost -p 5432 -U app_user -d currency_app -Fc -f "$FILE"

find "$BACKUP_DIR" -name 'currency_app_*.dump' -mtime +56 -delete

echo "Backup saved: $FILE"