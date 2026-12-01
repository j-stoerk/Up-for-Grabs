#!/bin/sh
set -eu
export UFG_DATA_DIR="${UFG_DATA_DIR:-/data}"
mkdir -p "$UFG_DATA_DIR"
if [ -n "${UFG_BACKUP_BUCKET:-}" ]; then
    : "${AWS_ACCESS_KEY_ID:?set the replication credential}"
    : "${AWS_SECRET_ACCESS_KEY:?set the replication credential}"
    : "${UFG_BACKUP_KEY:?set the hidden-data encryption key}"
    litestream restore -if-db-not-exists -if-replica-exists -config deploy/litestream.yml "$UFG_DATA_DIR/ufg.sqlite3"
    exec litestream replicate -config deploy/litestream.yml -exec "python -m ufg.server --host 0.0.0.0"
fi
exec python -m ufg.server --host 0.0.0.0
