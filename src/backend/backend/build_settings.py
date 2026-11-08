"""Image static collection uses no deployment credentials or live database."""
from .settings import *  # noqa: F403

STATIC_ROOT = '/static'
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
