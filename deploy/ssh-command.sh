#!/usr/bin/env bash
# Install root-owned; use as the authorized_keys forced command with restrict.
set -euo pipefail
read -r operation image commit extra <<< "${SSH_ORIGINAL_COMMAND:-}"
[[ "$operation" == release && -z "${extra:-}" ]] || { echo 'Only release IMAGE COMMIT is allowed' >&2; exit 2; }
# shellcheck source=deploy/lib.sh
source /opt/trivia/deploy/lib.sh
validate_release "$image" "$commit"
exec bash /opt/trivia/deploy/release.sh "$image" "$commit"
