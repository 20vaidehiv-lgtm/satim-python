from typing import Any

from captcha.fields import CaptchaField
from django import forms

from satim.django.forms import CheckoutForm
from shop.texts import TEXTS, language


class TicketForm(CheckoutForm):
    seats = forms.TypedChoiceField(coerce=int, choices=[(n, str(n)) for n in range(1, 5)])
    captcha = CaptchaField()
    field_order = ("seats", "captcha", "accept_terms")

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        texts = TEXTS[language()]
        self.fields["seats"].label = texts["seats"]
        self.fields["captcha"].label = texts["captcha"]
