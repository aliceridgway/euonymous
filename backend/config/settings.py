"""
Django settings for config project.

Configuration is loaded from environment variables via django-environ.
Optional repo-root `.env` is read when present (see `REPO_ROOT`).

JWT: access token in JSON; refresh token in httpOnly cookie only (browser clients).
Refresh rotation + blacklist: see SIMPLE_JWT below and AGENTS.md.
"""

from datetime import timedelta
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent

env = environ.Env(
    DEBUG=(bool, False),
    ACCESS_TOKEN_LIFETIME_MINUTES=(int, 15),
    REFRESH_TOKEN_LIFETIME_DAYS=(int, 7),
    REFRESH_COOKIE_SECURE=(bool, False),
    INVITATION_EXPIRY_DAYS=(int, 7),
    DJANGO_ENV=(str, "development"),
)

_env_file = REPO_ROOT / ".env"
if _env_file.is_file():
    environ.Env.read_env(_env_file)

SECRET_KEY = env(
    "SECRET_KEY",
    default="django-insecure-dev-only-set-SECRET_KEY-in-env",
)
DEBUG = env.bool("DEBUG", default=False)
DJANGO_ENV = (env("DJANGO_ENV", default="development") or "development").strip().lower()
IS_PRODUCTION = DJANGO_ENV == "production"

if IS_PRODUCTION and SECRET_KEY.startswith("django-insecure-dev-only-"):
    raise ImproperlyConfigured(
        "SECRET_KEY must be set via environment in production (DJANGO_ENV=production).",
    )

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    "rest_framework_simplejwt.token_blacklist",
    "meal_planning.infrastructure.orm",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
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

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default="postgresql://euonymous:euonymous_dev@127.0.0.1:5433/euonymous",
    )
}

_AUTH_PW = "django.contrib.auth.password_validation"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"{_AUTH_PW}.UserAttributeSimilarityValidator"},
    {"NAME": f"{_AUTH_PW}.MinimumLengthValidator"},
    {"NAME": f"{_AUTH_PW}.CommonPasswordValidator"},
    {"NAME": f"{_AUTH_PW}.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "meal_planning_infra_orm.User"

_access_minutes = env.int("ACCESS_TOKEN_LIFETIME_MINUTES", default=15)
_refresh_days = env.int("REFRESH_TOKEN_LIFETIME_DAYS", default=7)

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.AllowAny",),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Euonymous API",
    "DESCRIPTION": (
        "Meal planning API (household-scoped repertoire, schedule, menus, "
        "shopping lists). "
        "Send short-lived **JWT access** tokens in `Authorization: Bearer <access>`. "
        "**Refresh** tokens are issued only in an **httpOnly** cookie on "
        "login/register/refresh; they are not represented as a request body parameter "
        "in this schema."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SECURITY": [{"bearerAuth": []}],
    "APPEND_COMPONENTS": {
        "securitySchemes": {
            "bearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
            }
        }
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=_access_minutes),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=_refresh_days),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

REFRESH_COOKIE_NAME = env("REFRESH_COOKIE_NAME", default="refresh_token")
REFRESH_COOKIE_SECURE = env.bool("REFRESH_COOKIE_SECURE", default=False)
REFRESH_COOKIE_SAMESITE = env("REFRESH_COOKIE_SAMESITE", default="Lax")
REFRESH_COOKIE_PATH = env("REFRESH_COOKIE_PATH", default="/")

CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])
CORS_ALLOW_CREDENTIALS = True

CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

# When running behind nginx (TLS termination), trust the forwarded proto header so
# Django can correctly mark requests as secure (needed for redirects and cookies).
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=IS_PRODUCTION)

# Reasonable baseline for production.
# (Not exhaustive; treat `check --deploy` as the gate.)
SESSION_COOKIE_SECURE = env.bool("SESSION_COOKIE_SECURE", default=IS_PRODUCTION)
CSRF_COOKIE_SECURE = env.bool("CSRF_COOKIE_SECURE", default=IS_PRODUCTION)

# HSTS (configure carefully; enabling preload / long max-age has operational impact).
SECURE_HSTS_SECONDS = env.int(
    "SECURE_HSTS_SECONDS",
    default=0 if not IS_PRODUCTION else 3600,
)
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool(
    "SECURE_HSTS_INCLUDE_SUBDOMAINS",
    default=False,
)
SECURE_HSTS_PRELOAD = env.bool("SECURE_HSTS_PRELOAD", default=False)

# Household invitations: link target for email (SPA origin + path /invite?token=…)
FRONTEND_URL = env("FRONTEND_URL", default="http://localhost:5173")
INVITATION_EXPIRY_DAYS = env.int("INVITATION_EXPIRY_DAYS", default=7)

DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="webmaster@localhost")
EMAIL_BACKEND = env(
    "EMAIL_BACKEND",
    default="django.core.mail.backends.console.EmailBackend",
)
