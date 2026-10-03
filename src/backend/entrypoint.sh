#!/bin/bash
set -e

echo "============================================"
echo "  Trivia App - Docker Startup"
echo "============================================"

echo ""
echo "[1/4] Waiting for MySQL to be ready..."
until python -c "
import MySQLdb
try:
    MySQLdb.connect(
        host='${DB_HOST}',
        user='${DB_USER}',
        passwd='${DB_PASSWORD}',
        db='${DB_NAME}'
    )
    exit(0)
except Exception as e:
    exit(1)
" 2>/dev/null; do
    echo "  MySQL not ready yet â€” retrying in 2s..."
    sleep 2
done
echo "  MySQL is ready!"

echo ""
echo "[2/4] Running database migrations..."
python manage.py migrate --no-input

echo ""
echo "[3/4] Creating superuser (skipped if already exists)..."
python manage.py createsuperuser --no-input 2>/dev/null \
    && echo "  Superuser created: ${DJANGO_SUPERUSER_USERNAME}" \
    || echo "  Superuser already exists â€” skipping."

echo ""
echo "[4/4] Starting Django development server..."
echo ""
echo "  App running at:        http://localhost:8000/"
echo "  Admin panel at:        http://localhost:8000/admin/"
echo "  Admin credentials:     ${DJANGO_SUPERUSER_USERNAME} / ${DJANGO_SUPERUSER_PASSWORD}"
echo ""
echo "============================================"

exec python manage.py runserver 0.0.0.0:8000
