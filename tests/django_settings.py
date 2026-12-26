"""A small shop for the tests. `DATABASE=postgres` tests the locks for real."""

import os

SECRET_KEY = "tests"
USE_TZ = True
LANGUAGE_CODE = "fr"
ROOT_URLCONF = "tests.django_urls"
STATIC_URL = "static/"
ALLOWED_HOSTS = ["testserver"]
DEFAULT_FROM_EMAIL = "shop@example.com"
MAILERS = {"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}}  # 6.1
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.messages",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "satim.django",
]
MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": "localhost",
        "NAME": "satim",
        "USER": "postgres",
        "PASSWORD": "postgres",
    }
    if os.environ.get("DATABASE") == "postgres"
    else {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}
}
# The address comes from the fake server that each test starts.
SATIM = {
    "USERNAME": "fake",
    "PASSWORD": "fake",
    "TERMINAL_ID": "E000000001",
    "MERCHANT_NAME": "Librairie El Kitab",
}
