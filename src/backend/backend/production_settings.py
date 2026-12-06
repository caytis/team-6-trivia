"""Production-only policy; development settings remain unchanged."""
import os
import ipaddress
import re
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

from .settings import *  # noqa: F403


def required(name):
    value = os.environ.get(name, '').strip()
    if not value:
        raise ImproperlyConfigured(f'{name} is required')
    return value


def explicit_host(host):
    if not host or host.startswith('.') or any(character.isspace() for character in host):
        return False
    # Bracketed IPv6 is Django's explicit host form; a port is never a host.
    if host.startswith('[') and host.endswith(']'):
        try:
            return ipaddress.ip_address(host[1:-1]).version == 6
        except ValueError:
            return False
    if re.fullmatch(r'[0-9.]+', host):
        try:
            return ipaddress.ip_address(host).version == 4
        except ValueError:
            return False
    label = r'[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?'
    return len(host) <= 253 and re.fullmatch(label + r'(?:\.' + label + r')*', host) is not None


def explicit_origin(origin):
    try:
        url = urlsplit(origin)
        hostname = url.hostname or ''
        host = '[' + hostname + ']' if ':' in hostname else hostname
        return (url.scheme == 'https' and explicit_host(host)
                and not url.username and not url.password
                and not url.path and not url.query and not url.fragment
                and (url.port is None or 1 <= url.port <= 65535)
                and not any(character.isspace() for character in origin))
    except ValueError:
        return False


SECRET_KEY = required('DJANGO_SECRET_KEY')
if len(SECRET_KEY) < 50 or SECRET_KEY.startswith('django-insecure-'):
    raise ImproperlyConfigured('DJANGO_SECRET_KEY must be a strong production key')
DEBUG = False
ALLOWED_HOSTS = [host.strip() for host in required('DJANGO_ALLOWED_HOSTS').split(',')]
if not all(explicit_host(host) for host in ALLOWED_HOSTS):
    raise ImproperlyConfigured('DJANGO_ALLOWED_HOSTS must list explicit hostnames')
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in required('DJANGO_CSRF_TRUSTED_ORIGINS').split(',')]
if not all(explicit_origin(origin) for origin in CSRF_TRUSTED_ORIGINS):
    raise ImproperlyConfigured('DJANGO_CSRF_TRUSTED_ORIGINS must list explicit HTTPS origins')
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': required('DB_NAME'),
        'USER': required('DB_USER'),
        'PASSWORD': required('DB_PASSWORD'),
        'HOST': required('DB_HOST'),
        'PORT': os.environ.get('DB_PORT', '3306'),
        'CONN_MAX_AGE': 60,
        'OPTIONS': {'connect_timeout': 5},
    }
}
ROOT_URLCONF = 'backend.production_urls'
STATIC_ROOT = os.environ.get('STATIC_ROOT', '/static')
APP_COMMIT = os.environ.get('APP_COMMIT', 'unknown')
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_HSTS_SECONDS = 3600
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
# Only Caddy is exposed publicly. It overwrites forwarded headers.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
# HTTPS redirect is enforced by Caddy, allowing private readiness probes over HTTP.
SECURE_SSL_REDIRECT = False
LOGGING = {
    'version': 1, 'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'WARNING'},
}

PASSWORD_RESET_ORIGIN = required('PASSWORD_RESET_ORIGIN')
if not explicit_origin(PASSWORD_RESET_ORIGIN) or PASSWORD_RESET_ORIGIN not in CSRF_TRUSTED_ORIGINS:
    raise ImproperlyConfigured('PASSWORD_RESET_ORIGIN must be a trusted HTTPS origin')
reset_host = urlsplit(PASSWORD_RESET_ORIGIN).hostname
if ':' in reset_host:
    reset_host = f'[{reset_host}]'
if reset_host.lower() not in {host.lower() for host in ALLOWED_HOSTS}:
    raise ImproperlyConfigured('PASSWORD_RESET_ORIGIN host must be in DJANGO_ALLOWED_HOSTS')
PASSWORD_RECOVERY_IP_HEADER = 'HTTP_X_TRIVIA_CLIENT_IP'
EMAIL_PROVIDER = os.environ.get('EMAIL_PROVIDER', 'smtp').strip()
if EMAIL_PROVIDER == 'azure':
    EMAIL_BACKEND = 'backend.azure_email.EmailBackend'
    AZURE_EMAIL_ENDPOINT = required('AZURE_EMAIL_ENDPOINT')
    endpoint = urlsplit(AZURE_EMAIL_ENDPOINT)
    if (not explicit_origin(AZURE_EMAIL_ENDPOINT)
            or not (endpoint.hostname or '').endswith('.communication.azure.com')
            or endpoint.port is not None):
        raise ImproperlyConfigured('AZURE_EMAIL_ENDPOINT must be an Azure Communication Services HTTPS endpoint')
    DEFAULT_FROM_EMAIL = required('AZURE_EMAIL_FROM')
else:
    if EMAIL_PROVIDER != 'smtp':
        raise ImproperlyConfigured('EMAIL_PROVIDER must be azure or smtp')
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = required('SMTP_HOST')
    EMAIL_HOST_USER = required('SMTP_USERNAME')
    EMAIL_HOST_PASSWORD = required('SMTP_PASSWORD')
    DEFAULT_FROM_EMAIL = required('SMTP_FROM_EMAIL')
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 5
