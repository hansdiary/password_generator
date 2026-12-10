from .base import *  # noqa: F401,F403
from .base import REST_FRAMEWORK, env

SECRET_KEY = "test-secret-key-uniquement-pour-les-tests-automatises-0123456789"
DEBUG = False
ALLOWED_HOSTS = ["testserver", "localhost"]

# PostgreSQL recommandé en CI (DATABASE_URL) ; SQLite en repli pour un lancement rapide.
DATABASES = {"default": env.db("TEST_DATABASE_URL", default="sqlite:///:memory:")}
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
FRONTEND_BASE_URL = "https://app.test"

REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {
        key: "10000/min" for key in REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
    },
}
