"""Prototype-only settings: uses real trivia models in a disposable MySQL DB."""
import os

SECRET_KEY = "isolated-architecture-prototype-only"
DEBUG = False
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
INSTALLED_APPS = ["trivia"]
ROOT_URLCONF = "probe_server"
MIDDLEWARE = []
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
DATABASES = {"default": {
    "ENGINE": "django.db.backends.mysql",
    "HOST": os.environ["PROBE_DB_HOST"],
    "NAME": os.environ["PROBE_DB_NAME"],
    "USER": os.environ["PROBE_DB_USER"],
    "PASSWORD": os.environ["PROBE_DB_PASSWORD"],
    "CONN_MAX_AGE": 0,
    "OPTIONS": {"charset": "utf8mb4"},
}}
if DATABASES["default"]["NAME"] != "architecture_probe":
    raise RuntimeError("Prototype is restricted to its dedicated database.")
