FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends default-libmysqlclient-dev gcc pkg-config && rm -rf /var/lib/apt/lists/*
COPY src/backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY src/backend /app/backend
COPY tools/architecture_probe /app/probe
ENV PYTHONPATH=/app/backend:/app/probe DJANGO_SETTINGS_MODULE=probe_settings PYTHONUNBUFFERED=1
WORKDIR /app/probe
CMD ["python", "run_probe.py"]
