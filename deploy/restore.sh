#!/usr/bin/env bash
# Explicit, offline operator operation: restoring overwrites database data.
set -euo pipefail
# shellcheck source=deploy/lib.sh
source "$(dirname -- "$0")/lib.sh"
[[ "${2:-}" == --confirm-data-replacement ]] || {
  echo 'Usage: restore.sh BACKUP.sql.gz --confirm-data-replacement (stop app first)' >&2; exit 2;
}
backup="${1:?Backup path required}"
gzip -t "$backup"
load_config
read -r APP_IMAGE _ < "$STATE_DIR/current"
export APP_IMAGE
exec 9>"$STATE_DIR/release.lock"
flock -n 9 || { echo 'Another release is active' >&2; exit 3; }
dc stop app caddy
# Variables expand inside the database container.
# shellcheck disable=SC2016
gzip -dc "$backup" | dc exec -T db sh -c 'export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"; exec mysql -uroot "$MYSQL_DATABASE"'
echo 'Restore finished. Review schema compatibility before restarting app/caddy.'
