#!/usr/bin/env bash
# Operator-only: review database compatibility before invoking.
set -euo pipefail
# shellcheck source=deploy/lib.sh
source "$(dirname -- "$0")/lib.sh"
load_config
exec 9>"$STATE_DIR/release.lock"
flock -n 9 || { echo 'Another release is active' >&2; exit 3; }
target="${1:-previous}"
[[ "$target" == previous || "$target" == current ]] || { echo 'Choose previous or current' >&2; exit 2; }
read -r image commit < "$STATE_DIR/$target"
validate_release "$image" "$commit"
export APP_IMAGE="$image"
dc pull app caddy
verify_image "$image" "$commit"
dc up -d --wait --wait-timeout 120 app caddy
check_release "$commit"
if [[ "$target" == previous ]]; then
  cp -- "$STATE_DIR/current" "$STATE_DIR/rollback-from"
  cp -- "$STATE_DIR/previous" "$STATE_DIR/current.tmp"
  mv -- "$STATE_DIR/current.tmp" "$STATE_DIR/current"
fi
echo "Redeployed $commit; database migrations were not reversed."
