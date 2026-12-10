from .base import *  # noqa: F403

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Caddy, the only way in, sends the HSTS header and publishes HTTPS only.
SILENCED_SYSTEM_CHECKS = ["security.W004", "security.W008"]
