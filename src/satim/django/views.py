"""The pages the customer sees after SATIM. Their address holds a token that nobody can guess."""

import logging
import uuid
from datetime import timedelta
from smtplib import SMTPException

from django.core.mail import EmailMessage
from django.db.models import F
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone, translation
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

from satim._texts import TEXTS
from satim.django.forms import ReceiptEmailForm
from satim.django.models import Payment
from satim.errors import SatimError
from satim.receipts import Receipt

logger = logging.getLogger("satim")

MAX_EMAILS = 5
"""Per payment, so that nobody uses the shop to send mail to strangers."""


@never_cache
@require_safe
def result(request: HttpRequest, token: uuid.UUID) -> HttpResponse:
    """SATIM sends the customer here. The page asks SATIM itself: the address proves nothing."""
    payment = get_object_or_404(Payment, token=token)
    status = 200
    if _needs_check(payment):
        try:
            payment.sync()
        except SatimError:
            # The page says "being checked", and `satim_reconcile` will ask again.
            logger.warning("payment %s: SATIM did not answer", payment, exc_info=True)
        except Exception:
            # The shop's own receiver failed, maybe after the customer paid. Same page: it says
            # not to pay twice, and asks again. The status tells your monitoring.
            logger.exception("payment %s: a signal receiver failed", payment)
            status = 500
    context = {
        "payment": payment,
        "receipt": payment.receipt,
        "is_waiting": payment.state in (Payment.State.CREATED, Payment.State.PENDING),
        "texts": TEXTS[payment.satim_language],
        "direction": "rtl" if payment.language == "ar" else "ltr",
        "email": request.GET.get("email"),
        "can_email": payment.emails_sent < MAX_EMAILS,
    }
    with translation.override(payment.language):
        return render(request, "satim/result.html", context, status=status)


@never_cache
@require_safe
def receipt_pdf(request: HttpRequest, token: uuid.UUID) -> HttpResponse:
    _, receipt = _receipt_or_404(token)
    return HttpResponse(
        receipt.pdf(),
        content_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{receipt.filename}"'},
    )


@require_POST
def receipt_email(request: HttpRequest, token: uuid.UUID) -> HttpResponse:
    payment, receipt = _receipt_or_404(token)
    form = ReceiptEmailForm(request.POST)
    is_sent = form.is_valid() and _send(payment, receipt, form.cleaned_data["email"])
    return redirect(f"{payment.get_absolute_url()}?email={'sent' if is_sent else 'failed'}")


def _needs_check(payment: Payment) -> bool:
    if payment.was_paid:
        return False
    if payment.state == Payment.State.PENDING or payment.checked_at is None:
        return True
    # Refused or expired: ask again, in case SATIM changed its mind, but not at each refresh.
    return timezone.now() - payment.checked_at > timedelta(seconds=10)


def _receipt_or_404(token: uuid.UUID) -> tuple[Payment, Receipt]:
    payment = get_object_or_404(Payment, token=token)
    if payment.receipt is None:
        raise Http404("This payment has no receipt")
    return payment, payment.receipt


def _send(payment: Payment, receipt: Receipt, address: str) -> bool:
    allowed = Payment.objects.filter(pk=payment.pk, emails_sent__lt=MAX_EMAILS)
    if not allowed.update(emails_sent=F("emails_sent") + 1):
        return False
    texts = TEXTS[payment.satim_language]
    rows = "\n".join(f"{label}: {value}" for label, value in receipt.rows)
    message = EmailMessage(
        subject=f"{texts.email_subject} {payment.order_number}",
        body=f"{texts.email_body}\n\n{rows}\n\n{texts.help}\n",
        to=[address],
    )
    message.attach(receipt.filename, receipt.pdf(), "application/pdf")
    try:
        return bool(message.send())
    except (SMTPException, OSError):
        logger.exception("payment %s: the receipt was not sent", payment)
        return False
