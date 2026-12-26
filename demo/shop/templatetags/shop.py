from decimal import Decimal
from typing import cast

from django import template

from satim import Language
from satim.receipts import format_amount

register = template.Library()


@register.filter
def in_language(texts: dict[str, str], language: str) -> str:
    return texts[language]


@register.filter
def dinars(amount: Decimal | int, language: str) -> str:
    return format_amount(Decimal(amount), cast(Language, language))
