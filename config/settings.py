"""Django settings. Everything deploy-specific comes from environment variables."""
import mimetypes
import os
import socket
import struct
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

# Ensure .webmanifest files are served with the standard JSON MIME type across all platforms
mimetypes.add_type("application/manifest+json", ".webmanifest")

BASE_DIR = Path(__file__).resolve().parent.parent


ENV_FILE_SETTINGS = (
    "DEBUG", "DEV_LOGIN", "SECRET_KEY", "INSECURE_COOKIES", "GEMINI_API_KEY",
    "AI_MODEL", "EMBED_MODEL", "ONLINE_TTS", "EMAIL_HOST", "EMAIL_PORT",
    "EMAIL_HOST_USER", "EMAIL_HOST_PASSWORD", "EMAIL_USE_TLS", "DEFAULT_FROM_EMAIL",
    "SITE_URL", "TRUSTED_PROXY",
)


def _load_env_file(path):
    """Read the settings named above from a local .env file. Real environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, found, value = line.partition("=")
        if found and name.strip() in ENV_FILE_SETTINGS and value.strip():
            os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


_load_env_file(BASE_DIR / ".env")
DEBUG = os.environ.get("DEBUG", "0") == "1"

SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-insecure-key"
    else:
        raise ImproperlyConfigured("Set the SECRET_KEY environment variable (or DEBUG=1 for local use).")

ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",") if h.strip()]
render_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if render_host:
    ALLOWED_HOSTS.append(render_host)
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
if render_host:
    CSRF_TRUSTED_ORIGINS.append(f"https://{render_host}")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "learn",
]

MIDDLEWARE = [
    "learn.middleware.HealthCheckMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "learn.middleware.SecurityHeadersMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

DATABASES = {"default": dj_database_url.config(default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=600)}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

PASSWORD_RESET_TIMEOUT = 3600  # 1 hour

# Sessions: 8 hours by default, or 14 days with "Keep me signed in"
SESSION_COOKIE_AGE = 28800
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

# Security headers
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

_render_url = (os.environ.get("RENDER_EXTERNAL_URL") or "").strip()
SITE_URL = (os.environ.get("SITE_URL") or _render_url or "http://localhost:8000").rstrip("/")
TRUSTED_PROXY = os.environ.get("TRUSTED_PROXY", "0") == "1"

# Email settings
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT") or "587")
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL") or "LearnBridge <noreply@learnbridge.local>"

if EMAIL_HOST:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
elif DEBUG:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
else:
    EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"

LANGUAGE_CODE = "en-in"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = False
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# the built React app (frontend/dist) is served from the site root
WHITENOISE_ROOT = BASE_DIR / "frontend" / "dist"
WHITENOISE_INDEX_FILE = False
WHITENOISE_MIMETYPES = {".webmanifest": "application/manifest+json"}
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "teacher_login"
LOGIN_REDIRECT_URL = "teacher_home"
LOGOUT_REDIRECT_URL = "home"

# LearnBridge settings
DEV_LOGIN = DEBUG and os.environ.get("DEV_LOGIN", "1") == "1"


def _default_gateway(route_file="/proc/net/route"):
    """The address Docker shows for requests from the host computer. None where there is no such file."""
    try:
        for line in Path(route_file).read_text().splitlines()[1:]:
            fields = line.split()
            if fields[1] == "00000000":
                return socket.inet_ntoa(struct.pack("<L", int(fields[2], 16)))
    except (OSError, IndexError, ValueError):
        pass
    return None


# Inside Docker the host computer is not 127.0.0.1. Only switch this on when the port is published on 127.0.0.1
# (as docker-compose.yml does), or other computers could use the passwordless login.
DEV_LOGIN_EXTRA_IPS = ()
if DEV_LOGIN and os.environ.get("DEV_LOGIN_DOCKER", "0") == "1":
    DEV_LOGIN_EXTRA_IPS = tuple(filter(None, [_default_gateway()]))
TEACHER_CODE = os.environ.get("TEACHER_CODE", "teacher" if DEBUG else "")
# Maths only for now. Set SUBJECTS=maths,science,social,english,hindi,kannada to bring the others back.
ENABLED_SUBJECTS = [s.strip() for s in os.environ.get("SUBJECTS", "maths").split(",") if s.strip()]
MAX_BOOK_MB = int(os.environ.get("MAX_BOOK_MB", "25"))
# Optional: with a Gemini API key, teachers can also have questions written from the book's own text.
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
AI_MODEL = os.environ.get("AI_MODEL") or "gemini-3.1-flash-lite"     # small and low-cost
EMBED_MODEL = os.environ.get("EMBED_MODEL") or "gemini-embedding-2"
AI_QUESTIONS = bool(GEMINI_API_KEY)
ONLINE_TTS = os.environ.get("ONLINE_TTS", "1") == "1"

if not DEBUG:
    SESSION_COOKIE_SECURE = os.environ.get("INSECURE_COOKIES", "0") != "1"
    CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_CONTENT_TYPE_NOSNIFF = True
    # HSTS only when cookies are secure
    if SESSION_COOKIE_SECURE:
        SECURE_HSTS_SECONDS = 31536000

    _INSECURE_KEYS = (
        "dev-only-insecure-key",
        "insecure-secret-key-change-me",
        "django-insecure-compose-key-replace-in-production",
        "local-compose-key-change-me-before-sharing",
    )
    if SECRET_KEY in _INSECURE_KEYS or len(SECRET_KEY) < 32:
        import warnings
        warnings.warn(
            "SECURITY WARNING: SECRET_KEY is set to a default value or is shorter than 32 characters. "
            "Set a random, cryptographically strong SECRET_KEY in production.",
            UserWarning,
        )

# Logging configuration: console output, level controlled via LOG_LEVEL env var.
# Sensitive information (passwords, tokens, credentials) is strictly excluded from logs.
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": LOG_LEVEL,
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "django.security.DisallowedHost": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        "learn": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
    },
}
