import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv("DJANGO_DEBUG", "1") == "1"
IGDB_CLIENT_ID = os.getenv("IGDB_CLIENT_ID", "").strip()
IGDB_CLIENT_SECRET = os.getenv("IGDB_CLIENT_SECRET", "").strip()
IGDB_DEMO = (
    DEBUG
    and os.getenv("GAMEFOLIO_DEMO", "0") == "1"
    and not (IGDB_CLIENT_ID or IGDB_CLIENT_SECRET)
)
SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY", "django-insecure-gamefolio-local-development"
)
if not DEBUG and not os.getenv("DJANGO_SECRET_KEY"):
    raise ImproperlyConfigured("DJANGO_SECRET_KEY is required outside development.")
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
ROOT_URLCONF = "gamefolio.urls"
WSGI_APPLICATION = "gamefolio.wsgi.application"
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "collection",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.getenv(
            "GAMEFOLIO_DB",
            BASE_DIR / ("db.demo.sqlite3" if IGDB_DEMO else "db.sqlite3"),
        ),
        "OPTIONS": {"transaction_mode": "IMMEDIATE"},
    }
}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{validator}"}
    for validator in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_ROOT = Path(
    os.getenv(
        "GAMEFOLIO_MEDIA_ROOT",
        BASE_DIR / ("private-media-demo" if IGDB_DEMO else "private-media"),
    )
)
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "collection:index"
LOGOUT_REDIRECT_URL = "login"
if (
    not DEBUG
    and (IGDB_CLIENT_ID or IGDB_CLIENT_SECRET)
    and os.getenv("GAMEFOLIO_IGDB_TERMS_CONFIRMED") != "1"
):
    raise ImproperlyConfigured(
        "Confirm IGDB storage and sharing terms before live pilot use."
    )

EMAIL_BACKEND = (
    "django.core.mail.backends.console.EmailBackend"
    if DEBUG
    else "django.core.mail.backends.smtp.EmailBackend"
)
EMAIL_HOST = os.getenv("DJANGO_EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.getenv("DJANGO_EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("DJANGO_EMAIL_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("DJANGO_EMAIL_PASSWORD", "")
EMAIL_USE_SSL = os.getenv("DJANGO_EMAIL_SSL", "0") == "1"
EMAIL_USE_TLS = not EMAIL_USE_SSL and os.getenv("DJANGO_EMAIL_TLS", "1") == "1"
DEFAULT_FROM_EMAIL = os.getenv("DJANGO_FROM_EMAIL", "GameFolio <no-reply@localhost>")
EMAIL_TIMEOUT = 10
PASSWORD_RESET_TIMEOUT = 3600

SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_SSL_REDIRECT = not DEBUG
SECURE_HSTS_SECONDS = 0 if DEBUG else 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = os.getenv("DJANGO_HSTS_PRELOAD", "0") == "1" and not DEBUG
