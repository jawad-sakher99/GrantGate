import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
CALL_RULES_PATH = BASE_DIR.parent / "config" / "call_rules.json"
# Uploaded files. Served only through an endpoint that checks who is asking.
MEDIA_ROOT = BASE_DIR.parent / "media"

env = os.environ.get

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = False
ALLOWED_HOSTS = env("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
CSRF_TRUSTED_ORIGINS = [o for o in env("CSRF_TRUSTED_ORIGINS", "").split(",") if o]

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "rest_framework",
    "mozilla_django_oidc",
    "accounts",
    "audit",
    "grants",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Amman"
USE_TZ = True

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "grantgate"),
        "USER": env("POSTGRES_USER", "grantgate_user"),
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
        "HOST": env("DB_HOST", "db"),
        "PORT": env("DB_CONTAINER_PORT", "5432"),
    }
}

# Cookie names are specific because other services on localhost share the cookie jar.
SESSION_COOKIE_NAME = "grantgate_sessionid"
SESSION_COOKIE_AGE = 8 * 3600  # one working day, then sign in again
CSRF_COOKIE_NAME = "grantgate_csrftoken"

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["accounts.auth.GrantGateOIDCBackend"]

# The issuer and the login/logout pages are what the browser sees; the other
# endpoints are what this container can reach.
OIDC_OP_ISSUER = env("OIDC_ISSUER", "http://localhost:18080/realms/grantgate")
_internal = env("OIDC_INTERNAL_URL", "http://oidc:8080/realms/grantgate")
OIDC_OP_AUTHORIZATION_ENDPOINT = f"{OIDC_OP_ISSUER}/protocol/openid-connect/auth"
OIDC_OP_LOGOUT_ENDPOINT = f"{OIDC_OP_ISSUER}/protocol/openid-connect/logout"
OIDC_OP_TOKEN_ENDPOINT = f"{_internal}/protocol/openid-connect/token"
OIDC_OP_USER_ENDPOINT = f"{_internal}/protocol/openid-connect/userinfo"
OIDC_OP_JWKS_ENDPOINT = f"{_internal}/protocol/openid-connect/certs"
OIDC_RP_CLIENT_ID = env("OIDC_CLIENT_ID", "grantgate")
OIDC_RP_CLIENT_SECRET = env("OIDC_CLIENT_SECRET", "unset")
OIDC_RP_SIGN_ALGO = "RS256"
OIDC_RP_SCOPES = "openid email profile"
OIDC_USE_PKCE = True
OIDC_CREATE_USER = False
OIDC_STORE_ID_TOKEN = True
OIDC_OP_LOGOUT_URL_METHOD = "accounts.auth.provider_logout"
LOGIN_REDIRECT_URL = "/"
LOGIN_REDIRECT_URL_FAILURE = "/?login=failed"
LOGOUT_REDIRECT_URL = "/"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["accounts.auth.SessionAuth"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "EXCEPTION_HANDLER": "config.errors.exception_handler",
}

EMAIL_HOST = env("EMAIL_HOST", "mailpit")
EMAIL_PORT = int(env("EMAIL_PORT", "1025"))
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "grantgate@grantgate.test")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"grants": {"handlers": ["console"], "level": "INFO"}},
}
