#!/usr/bin/env bash
# Shared host operations; source from a script that enables set -euo pipefail.
DEPLOY_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${TRIVIA_ENV_FILE:-/etc/trivia/production.env}"
STATE_DIR="${TRIVIA_STATE_DIR:-/var/lib/trivia}"
PYTHON="${PYTHON:-python3}"

validate_release() {
  [[ "${1:-}" =~ ^ghcr\.io/caytis/team-6-trivia@sha256:[a-f0-9]{64}$ ]] || {
    echo 'Expected an immutable team-6-trivia GHCR image digest' >&2; return 2;
  }
  [[ "${2:-}" =~ ^[a-f0-9]{40}$ ]] || { echo 'Expected a full commit SHA' >&2; return 2; }
}

load_config() {
  [[ -f "$ENV_FILE" ]] || { echo 'Missing protected production environment file' >&2; return 2; }
  set -a
  # Only an administrator-controlled, non-world-writable file may be used here.
  # shellcheck source=/dev/null
  source "$ENV_FILE"
  set +a
  umask 077
  mkdir -p "$STATE_DIR/backups"
}

dc() {
  docker compose --project-name trivia-production --env-file "$ENV_FILE" --file "$DEPLOY_DIR/compose.yml" "$@"
}

check_release() {
  local commit="$1" response
  response="$(curl --fail --silent --show-error --connect-timeout 5 --max-time 10 \
    --retry 6 --retry-delay 5 --retry-all-errors "https://$SITE_HOST/healthz/")"
  "$PYTHON" -c 'import json,sys; data=json.load(sys.stdin); assert data == {"status":"ok","commit":sys.argv[1]}, "Unexpected deployed commit"' "$commit" <<< "$response"
  curl --fail --silent --show-error --connect-timeout 5 --max-time 15 "https://$SITE_HOST/" >/dev/null
  curl --fail --silent --show-error --connect-timeout 5 --max-time 15 "https://$SITE_HOST/api/categories/" >/dev/null
}
