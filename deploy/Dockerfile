FROM caddy:2.10.2-alpine AS caddy
# Caddy listens on unprivileged internal ports; inherited file capabilities
# would prevent execution with Compose's cap_drop: ALL.
RUN setcap -r /usr/bin/caddy
FROM python:3.12-slim-bookworm AS build
RUN apt-get update && apt-get install -y --no-install-recommends default-libmysqlclient-dev gcc pkg-config \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY src/backend/requirements.txt src/backend/requirements.txt
COPY deploy/requirements.txt deploy/requirements.txt
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r deploy/requirements.txt

FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends libmariadb3 ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 trivia && useradd --uid 10001 --gid trivia --no-create-home trivia
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels
COPY --from=caddy /usr/bin/caddy /usr/bin/caddy
WORKDIR /app
COPY src/backend/ /app/
COPY src/frontend/ /frontend/
COPY deploy/Caddyfile /etc/caddy/Caddyfile
# Static collection needs installed apps but not the production secrets or database.
RUN python manage.py collectstatic --noinput --settings=backend.build_settings \
    && mkdir -p /data/caddy /config/caddy \
    && chown -R trivia:trivia /data /config
ARG APP_COMMIT=unknown
LABEL org.opencontainers.image.revision=${APP_COMMIT} \
    org.opencontainers.image.source=https://github.com/caytis/team-6-trivia
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DJANGO_SETTINGS_MODULE=backend.production_settings \
    FRONTEND_DIR=/frontend APP_COMMIT=${APP_COMMIT} XDG_DATA_HOME=/data XDG_CONFIG_HOME=/config
USER 10001:10001
EXPOSE 8000
CMD ["gunicorn", "backend.wsgi:application", "--bind=0.0.0.0:8000", "--workers=2", "--timeout=30", "--error-logfile=-", "--no-control-socket"]
