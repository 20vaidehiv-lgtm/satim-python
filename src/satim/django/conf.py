"""Reads the `SATIM` setting."""

from collections.abc import Mapping
from functools import lru_cache
from typing import Any, cast, get_args

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils.module_loading import import_string
from django.utils.translation import get_language

from satim import CERTIFICATION_URL, Endpoints, Language, SatimClient

CREDENTIALS = ("USERNAME", "PASSWORD", "TERMINAL_ID")
DEFAULTS: dict[str, Any] = {
    "BASE_URL": CERTIFICATION_URL,
    "ENDPOINTS": {},
    # A function that returns a `SatimClient`, or its dotted path. It replaces the lines above.
    "CLIENT": None,
    # Used when the language of the page is not Arabic, French or English.
    "LANGUAGE": "fr",
    # The name on the receipt.
    "MERCHANT_NAME": "",
    # "https://shop.dz": only to start a payment outside a request.
    "SITE_URL": "",
    # Seconds before a payment that stays unpaid is marked as expired.
    "EXPIRE_AFTER": 60 * 60,
}


def get(name: str) -> Any:
    options: Mapping[str, Any] = getattr(settings, "SATIM", {})
    if name in options:
        return options[name]
    if name in DEFAULTS:
        return DEFAULTS[name]
    raise ImproperlyConfigured(f'SATIM["{name}"] is missing in the settings')


@lru_cache(maxsize=1)
def get_client() -> SatimClient:
    """The client of this process, built from the settings at the first call."""
    custom = get("CLIENT")
    if custom is not None:
        factory = import_string(custom) if isinstance(custom, str) else custom
        return cast(SatimClient, factory())
    return SatimClient(
        username=get("USERNAME"),
        password=get("PASSWORD"),
        terminal_id=get("TERMINAL_ID"),
        base_url=get("BASE_URL"),
        endpoints=Endpoints(**get("ENDPOINTS")),
        language=get("LANGUAGE"),
    )


def forget_client(*, setting: str, **kwargs: object) -> None:
    """For the tests that change the settings."""
    if setting == "SATIM":
        get_client.cache_clear()


def current_language() -> Language:
    """The language of the current page, if SATIM has it."""
    code = (get_language() or "").partition("-")[0]
    return cast(Language, code if code in get_args(Language) else get("LANGUAGE"))
