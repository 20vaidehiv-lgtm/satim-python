"""`manage.py check` finds the mistakes in the `SATIM` setting."""

from collections.abc import Sequence
from typing import Any, get_args

from django.apps import AppConfig
from django.conf import settings
from django.core.checks import CheckMessage, Error, Tags, Warning, register

from satim import CERTIFICATION_URL, STAGING_URL, Language
from satim.django import conf


@register(Tags.security)
def check_settings(app_configs: Sequence[AppConfig] | None, **kwargs: Any) -> list[CheckMessage]:
    options = getattr(settings, "SATIM", None)
    if not isinstance(options, dict):
        return [Error("The SATIM setting is missing", id="satim.E001")]
    problems: list[CheckMessage] = []
    if not options.get("CLIENT"):
        problems += [
            Error(f'SATIM["{name}"] is missing or empty', id="satim.E002")
            for name in conf.CREDENTIALS
            if not options.get(name)
        ]
    unknown = set(options) - set(conf.CREDENTIALS) - set(conf.DEFAULTS)
    problems += [Error(f'SATIM["{name}"] does not exist', id="satim.E003") for name in unknown]
    if conf.get("LANGUAGE") not in get_args(Language):
        problems.append(Error('SATIM["LANGUAGE"] must be "ar", "fr" or "en"', id="satim.E004"))
    if not conf.get("MERCHANT_NAME"):
        problems.append(
            Warning(
                'SATIM["MERCHANT_NAME"] is empty: the receipts will not say who was paid',
                id="satim.W001",
            )
        )
    return problems


@register(Tags.security, deploy=True)
def check_deployment(app_configs: Sequence[AppConfig] | None, **kwargs: Any) -> list[CheckMessage]:
    if conf.get("CLIENT"):
        return []
    address = str(conf.get("BASE_URL"))
    if not address.startswith("https://"):
        text = 'SATIM["BASE_URL"] does not use HTTPS: the password would travel in clear'
        return [Warning(text, id="satim.W002")]
    if address.rstrip("/") in (CERTIFICATION_URL, STAGING_URL):
        text = 'SATIM["BASE_URL"] is a test server: anyone with a test card can "pay"'
        hint = "For real payments, use satim.PRODUCTION_URL or the address in SATIM's guide."
        return [Warning(text, hint=hint, id="satim.W003")]
    return []
