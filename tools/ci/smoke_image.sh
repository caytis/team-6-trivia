#!/usr/bin/env bash
# Integration test against a disposable project, never the production project.
set -euo pipefail
image="${1:?Pass the built application image}"
project="trivia-smoke-$(date +%s)-$$"
root="$(cd -- "$(dirname -- "$0")/../.." && pwd)"
# shellcheck source=deploy/lib.sh
source "$root/deploy/lib.sh"
scratch="$(mktemp -d)"
export APP_IMAGE="$image" SITE_HOST='http://localhost:8080'
export DJANGO_ALLOWED_HOSTS=localhost DJANGO_CSRF_TRUSTED_ORIGINS=https://localhost
export DJANGO_SECRET_KEY='ci-only-not-for-deployment-0123456789abcdef0123456789abcdef0123456789'
export MYSQL_ROOT_PASSWORD=ci-root-only DB_NAME=smoke DB_USER=smoke DB_PASSWORD=ci-db-only
export PASSWORD_RESET_ORIGIN=https://localhost SMTP_HOST=mail.invalid SMTP_USERNAME=smoke
export SMTP_PASSWORD=ci-only-unused SMTP_FROM_EMAIL=smoke@example.invalid
touch "$scratch/environment"
dc() {
  docker compose --project-name "$project" --env-file "$scratch/environment" \
    -f "$root/deploy/compose.yml" -f "$root/deploy/compose.smoke.yml" "$@"
}
cleanup() {
  status=$?
  trap - EXIT
  if [[ "$status" != 0 ]]; then dc logs --tail 80 app caddy >&2 || true; fi
  # This project and its volumes were created by this test; no production volumes.
  dc down --volumes --remove-orphans >/dev/null || true
  rm -rf -- "$scratch"
  exit "$status"
}
trap cleanup EXIT
dc config --quiet
# Both supported email providers must load from the production image. This
# Azure check does not acquire a token or send mail from disposable CI hosts.
dc run --rm --no-deps -e EMAIL_PROVIDER=azure \
  -e AZURE_EMAIL_ENDPOINT=https://smoke.communication.azure.com \
  -e AZURE_EMAIL_FROM=DoNotReply@smoke.azurecomm.net \
  -e SMTP_HOST= -e SMTP_USERNAME= -e SMTP_PASSWORD= -e SMTP_FROM_EMAIL= \
  app python -c 'from django.core.mail import get_connection; assert get_connection().__class__.__module__ == "backend.azure_email"'
dc up -d --wait --wait-timeout 180 db
dc run --rm --no-deps app python manage.py migrate --noinput
dc up -d --wait --wait-timeout 120 app caddy
address="$(dc port caddy 8080)"
base="http://$address"
for path in / /browse.html /api/categories/ /static/admin/css/base.css; do
  curl --fail --silent --show-error --max-time 10 -H 'Host: localhost' "$base$path" > /dev/null
done
curl --fail --silent --show-error --max-time 10 -H 'Host: localhost' "$base/healthz/" > "$scratch/health.json"
expected="$(docker image inspect "$image" --format '{{range .Config.Env}}{{println .}}{{end}}' | sed -n 's/^APP_COMMIT=//p')"
python -c 'import json,sys; assert json.load(open(sys.argv[1])) == {"status":"ok","commit":sys.argv[2]}' "$scratch/health.json" "$expected"
# Persistence through app replacement, using test data that lives only here.
dc exec -T app python manage.py shell -c "from trivia.models import Category; Category.objects.create(name='container-persistence-check')"
dc up -d --force-recreate --wait --wait-timeout 120 app
dc exec -T app python manage.py shell -c "from trivia.models import Category; assert Category.objects.filter(name='container-persistence-check').exists()"
# Logical backup and restore round-trip with disposable data.
# Variables expand inside the database container.
# shellcheck disable=SC2016
dc exec -T db sh -c 'export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"; mysqldump -uroot --single-transaction --no-tablespaces "$MYSQL_DATABASE"' > "$scratch/test-backup.sql"
dc exec -T app python manage.py shell -c "from trivia.models import Category; Category.objects.filter(name='container-persistence-check').delete()"
# A table created after the backup must not survive the recovery rehearsal.
# shellcheck disable=SC2016
dc exec -T db sh -c 'export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"; mysql -uroot "$MYSQL_DATABASE" -e "CREATE TABLE added_after_backup (id INT)"'
reset_database
# shellcheck disable=SC2016
dc exec -T db sh -c 'export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"; mysql -uroot "$MYSQL_DATABASE"' < "$scratch/test-backup.sql"
dc exec -T app python manage.py shell -c "from trivia.models import Category; assert Category.objects.filter(name='container-persistence-check').exists()"
dc exec -T app python manage.py shell -c "from django.db import connection; assert 'added_after_backup' not in connection.introspection.table_names()"
dc stop db
status="$(curl --silent --show-error --max-time 10 -o "$scratch/outage.json" -w '%{http_code}' -H 'Host: localhost' "$base/healthz/")"
[[ "$status" == 503 ]]
python -c 'import json,sys; assert json.load(open(sys.argv[1])) == {"status":"unavailable"}' "$scratch/outage.json"
echo 'Container smoke, persistence, backup/restore and database outage checks passed.'
