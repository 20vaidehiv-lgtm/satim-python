"""The payment receipt, with everything SATIM asks for. The PDF needs `satim-python[pdf]`."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Self

from satim._api import Language
from satim._texts import TEXTS
from satim.models import Payment

__all__ = ["Receipt", "format_amount"]

ALGIERS = timezone(timedelta(hours=1))  # no summer time in Algeria


def format_amount(amount: Decimal, language: Language) -> str:
    """`1500` gives `1 500,00 DZD`, or `1,500.00 DZD` in English."""
    text = f"{amount:,.2f}"
    if language != "en":
        text = text.replace(",", "\N{NO-BREAK SPACE}").replace(".", ",")
    return f"{text}\N{NO-BREAK SPACE}DZD"


@dataclass(frozen=True, slots=True, kw_only=True)
class Receipt:
    merchant: str
    order_id: str
    order_number: str
    amount: Decimal
    paid_at: datetime | None
    """With its time zone. The receipt shows the time in Algiers, or no date for `None`."""
    approval_code: str | None = None
    message: str | None = None
    masked_card: str | None = None
    refunded: Decimal = Decimal(0)
    language: Language = "fr"

    def __post_init__(self) -> None:
        if self.paid_at is not None and self.paid_at.tzinfo is None:
            raise ValueError("paid_at needs a time zone")

    @classmethod
    def of(
        cls,
        payment: Payment,
        *,
        merchant: str,
        paid_at: datetime | None = None,
        language: Language = "fr",
    ) -> Self:
        """The receipt of a payment that `confirm()` or `status()` returned.

        `paid_at` is used if SATIM does not give the date: only `status()` has it.
        """
        if not (payment.is_paid or payment.is_refunded):
            raise ValueError(f"order {payment.order_id} is not paid: it has no receipt")
        amount = payment.amount or Decimal(0)
        left = amount if payment.deposited_amount is None else payment.deposited_amount
        return cls(
            merchant=merchant,
            order_id=payment.order_id,
            order_number=payment.order_number or "",
            amount=amount,
            paid_at=payment.paid_at or paid_at,
            approval_code=payment.approval_code,
            message=payment.message,
            masked_card=payment.masked_card,
            refunded=amount - left if payment.is_refunded else Decimal(0),
            language=language,
        )

    @property
    def title(self) -> str:
        return TEXTS[self.language].receipt

    @property
    def rows(self) -> list[tuple[str, str]]:
        """The lines of the receipt: a label and its value. Empty ones are left out."""
        texts = TEXTS[self.language]
        refunded = format_amount(self.refunded, self.language) if self.refunded else ""
        date = f"{self.paid_at.astimezone(ALGIERS):%d/%m/%Y %H:%M}" if self.paid_at else ""
        rows = [
            (texts.merchant, self.merchant),
            (texts.order_number, self.order_number),
            (texts.order_id, self.order_id),
            (texts.approval_code, self.approval_code or ""),
            (texts.date, date),
            (texts.amount, format_amount(self.amount, self.language)),
            (texts.refunded, refunded),
            (texts.method, texts.method_name),
            (texts.card, self.masked_card or ""),
        ]
        return [row for row in rows if row[1]]

    @property
    def filename(self) -> str:
        return f"receipt-{self.order_number}.pdf"

    def pdf(self) -> bytes:
        """The receipt as a PDF file."""
        try:
            from satim.receipts._pdf import render
        except ModuleNotFoundError as error:
            raise ModuleNotFoundError(
                f'{error}. The PDF receipt needs: pip install "satim-python[pdf]"', name=error.name
            ) from error
        return render(self)
