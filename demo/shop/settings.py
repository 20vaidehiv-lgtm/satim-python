"""Settings of the demo shop. `DEMO_URL` is its public address; Render gives it by itself."""

import os
import secrets
from pathlib import Path
from urllib.parse import urlsplit

from django.utils.csp import CSP

import satim.receipts

BASE_DIR = Path(__file__).resolve().parent.parent
DEMO_URL = os.environ.get("DEMO_URL") or os.environ.get("RENDER_EXTERNAL_URL")
DEMO_URL = (DEMO_URL or "http://127.0.0.1:8000").rstrip("/")
IS_HTTPS = DEMO_URL.startswith("https://")

# The demo starts empty each time, so the key can change too.
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_urlsafe(50)
DEBUG = False
ALLOWED_HOSTS = [urlsplit(DEMO_URL).hostname or "", "127.0.0.1", "localhost"]
CSRF_TRUSTED_ORIGINS = [DEMO_URL]
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = IS_HTTPS
if IS_HTTPS:  # the host ends HTTPS before the request reaches Django
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_CSP = {"default-src": [CSP.SELF], "img-src": [CSP.SELF, "data:"]}

INSTALLED_APPS = [
    "shop.apps.ShopConfig",
    "satim.django",
    "captcha",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.messages",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "shop.urls"
WSGI_APPLICATION = "shop.wsgi.application"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "shop.texts.context",
            ]
        },
    }
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("DEMO_DATABASE", BASE_DIR / "db.sqlite3"),
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "init_command": "PRAGMA journal_mode=WAL"},
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LANGUAGE_CODE = "fr"
LANGUAGES = [("ar", "العربية"), ("fr", "Français"), ("en", "English")]
TIME_ZONE = "Africa/Algiers"
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [("fonts", Path(satim.receipts.__file__).parent / "fonts")]
WHITENOISE_USE_FINDERS = True

# Visitors type any address in the receipt form: the demo never sends anything.
MAILERS = {"default": {"BACKEND": "django.core.mail.backends.dummy.EmailBackend"}}

CAPTCHA_CHALLENGE_FUNCT = "captcha.helpers.math_challenge"
CAPTCHA_MATH_CHALLENGE_OPERATOR = "x"
CAPTCHA_FONT_SIZE = 32
# Only for `visit.py`: any captcha is then solved by the word PASSED.
CAPTCHA_TEST_MODE = os.environ.get("CAPTCHA_TEST_MODE") == "1"

SATIM = {
    "CLIENT": "shop.bank.client",  # the fake server, in this process
    "MERCHANT_NAME": "Ciné Jasmin",
    "EXPIRE_AFTER": 20 * 60,
}
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"satim": {"handlers": ["console"], "level": "INFO"}},
}
