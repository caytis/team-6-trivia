#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=deploy/lib.sh
source "$(dirname -- "$0")/lib.sh"
validate_release "${1:-}" "${2:-}"
image="$1"; commit="$2"
load_config
export APP_IMAGE="$image"
exec 9>"$STATE_DIR/release.lock"
flock -n 9 || { echo 'Another release is active; retry later' >&2; exit 3; }
printf '%s %s\n' "$image" "$commit" > "$STATE_DIR/attempted"
trap 'echo "Release failed. Inspect attempted/current state and database compatibility before rollback." >&2' ERR
dc config --quiet
dc pull app caddy
verify_image "$image" "$commit"
dc up -d --wait --wait-timeout 180 db
bash "$DEPLOY_DIR/backup.sh" "$STATE_DIR/backups/$(date -u +%Y%m%dT%H%M%S)-$commit.sql.gz"
dc run --rm --no-deps app python manage.py migrate --noinput
dc up -d --wait --wait-timeout 120 app caddy
check_release "$commit"
if [[ -f "$STATE_DIR/current" ]] && [[ "$(cat -- "$STATE_DIR/current")" != "$image $commit" ]]; then
  cp -- "$STATE_DIR/current" "$STATE_DIR/previous"
fi
printf '%s %s\n' "$image" "$commit" > "$STATE_DIR/current.tmp"
mv -- "$STATE_DIR/current.tmp" "$STATE_DIR/current"
echo "Release healthy: $commit"
