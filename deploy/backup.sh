#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=deploy/lib.sh
source "$(dirname -- "$0")/lib.sh"
load_config
: "${APP_IMAGE:?Supply the current immutable image digest}"
output="${1:?Specify a backup .sql.gz destination}"
umask 077
trap 'rm -f -- "$output.part"' EXIT
# Variables expand inside the database container, never on the host command line.
# shellcheck disable=SC2016
dc exec -T db sh -c 'export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"; exec mysqldump -uroot --single-transaction --routines --triggers --events --set-gtid-purged=OFF --no-tablespaces "$MYSQL_DATABASE"' \
  | gzip > "$output.part"
gzip -t "$output.part"
mv -- "$output.part" "$output"
: "${BACKUP_STORAGE_ACCOUNT:?Configure private off-VM backup storage}"
: "${BACKUP_CONTAINER:?Configure private backup container}"
# VM managed identity must have container-scoped Blob Data Contributor access.
az login --identity --allow-no-subscriptions --output none
az storage blob upload --auth-mode login --account-name "$BACKUP_STORAGE_ACCOUNT" \
  --container-name "$BACKUP_CONTAINER" --name "$(basename -- "$output")" \
  --file "$output" --overwrite false --only-show-errors --output none
echo 'Database backup stored locally and off-VM; never upload database backups to Actions artifacts.'
