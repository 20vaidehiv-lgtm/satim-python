"""The life of a payment in the database, and what happens when something breaks."""

import dataclasses
import threading
from collections.abc import Callable
from datetime import timedelta
from decimal import Decimal
from io import StringIO
from typing import Any

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.core.management import CommandError, call_command
from django.db import connection, transaction
from django.test import Client, RequestFactory
from django.urls import reverse
from django.utils import timezone, translation
from pytest_django.fixtures import Settings

from satim import (
    OrderStatus,
    SatimApiError,
    SatimClient,
    SatimConnectionError,
    SatimValidationError,
)
from satim.django.models import Payment, Refund, RefundError, reconcile
from satim.django.signals import payment_paid
from satim.fake import FakeSatim, Refusal
from tests.conftest import Line

State = Payment.State
REFUND_500 = {"action": "refund", "amount": "500", "left": "1500"}


def new_payment(**changes: Any) -> Payment:
    data: dict[str, Any] = {"amount": 1500, "request": RequestFactory().get("/")}
    return Payment.objects.start(**(data | changes))


def paid_payment(fake: FakeSatim, **changes: Any) -> Payment:
    payment = new_payment(**changes)
    fake.pay(payment.order_id or "")
    payment.sync()
    assert payment.state == State.PAID
    return payment


def make_late(payment: Payment) -> None:
    Payment.objects.filter(pk=payment.pk).update(created_at=timezone.now() - timedelta(hours=2))
    payment.refresh_from_db()


# Starting


def test_start(shop: list[str], satim: SatimClient) -> None:
    with translation.override("ar-dz"):
        payment = new_payment(amount=Decimal("806.50"), reference="42", description="Two books")
    assert payment.state == State.PENDING
    assert payment.form_url.startswith("http://satim.test/payment/page?mdOrder=")
    assert (payment.reference, payment.language) == ("42", "ar")
    assert satim.confirm(payment.order_id or "").amount == Decimal("806.50")
    assert shop == []


def test_start_with_another_language_uses_the_default_one(shop: list[str]) -> None:
    with translation.override("de"):
        assert new_payment().language == "fr"


def test_start_outside_a_request(shop: list[str], fake: FakeSatim, settings: Settings) -> None:
    with pytest.raises(ImproperlyConfigured, match="SITE_URL"):
        new_payment(request=None)
    settings.SATIM = {**settings.SATIM, "SITE_URL": "https://shop.test/"}
    payment = new_payment(request=None)
    back = fake.pay(payment.order_id or "")
    assert back.startswith(f"https://shop.test/payments/{payment.token}/?orderId=")


@pytest.mark.parametrize("amount", [49, 1500.5, Decimal("100.001")])
def test_start_with_a_wrong_amount_saves_nothing(shop: list[str], amount: Any) -> None:
    with pytest.raises(SatimValidationError):
        new_payment(amount=amount)
    assert not Payment.objects.exists()


def test_start_when_satim_does_not_answer(shop: list[str], line: Line) -> None:
    line.is_cut = True
    with pytest.raises(SatimConnectionError):
        new_payment()
    payment = Payment.objects.get()
    assert payment.state == State.FAILED
    assert "no network" in payment.problem


# Checking


def test_paid_is_told_once(shop: list[str], fake: FakeSatim) -> None:
    payment = paid_payment(fake)
    payment.sync()
    reconcile()
    assert shop == ["paid"]
    assert payment.paid_at is not None
    assert payment.approval_code
    assert payment.message == "Votre paiement a été accepté"


def test_refused(shop: list[str], fake: FakeSatim) -> None:
    payment = new_payment()
    fake.refuse(payment.order_id or "", Refusal.EXPIRED_CARD)
    payment.sync()
    payment.sync()
    assert payment.state == State.FAILED
    assert payment.message == "Carte expirée"
    assert shop == ["failed"]


def test_expired_at_satim(shop: list[str], fake: FakeSatim) -> None:
    payment = new_payment()
    fake.expire(payment.order_id or "")
    payment.sync()
    assert payment.state == State.EXPIRED
    assert shop == ["failed"]


def test_a_customer_who_never_came_back(shop: list[str], fake: FakeSatim) -> None:
    paid, waiting = new_payment(), new_payment()
    fake.pay(paid.order_id or "")
    assert reconcile() == {"paid": 1, "pending": 1}
    paid.refresh_from_db()
    waiting.refresh_from_db()
    assert (paid.state, waiting.state) == (State.PAID, State.PENDING)
    assert shop == ["paid"]


def test_a_late_payment_expires_but_satim_has_the_last_word(
    shop: list[str], fake: FakeSatim
) -> None:
    payment = new_payment()
    make_late(payment)
    assert reconcile() == {"expired": 1}
    assert reconcile() == {}
    fake.pay(payment.order_id or "")
    payment.sync()
    assert payment.state == State.PAID
    assert shop == ["failed", "paid"]


def test_an_order_satim_forgot(shop: list[str]) -> None:
    payment = new_payment()
    Payment.objects.filter(pk=payment.pk).update(order_id="unknown")
    assert reconcile() == {"error": 1}
    make_late(payment)
    assert reconcile() == {"expired": 1}


def test_a_payment_that_never_reached_satim_expires(shop: list[str]) -> None:
    payment = Payment.objects.create(amount=100, language="fr")
    assert reconcile() == {"created": 1}
    make_late(payment)
    assert reconcile() == {"expired": 1}


def test_if_the_shop_fails_the_payment_is_tried_again(shop: list[str], fake: FakeSatim) -> None:
    broken, other = new_payment(reference="broken"), new_payment()
    for payment in (broken, other):
        fake.pay(payment.order_id or "")

    def deliver(payment: Payment, **kwargs: object) -> None:
        if payment.reference == "broken":
            raise RuntimeError("the shop has a bug")

    payment_paid.connect(deliver)
    try:
        assert reconcile() == {"error": 1, "paid": 1}
    finally:
        payment_paid.disconnect(deliver)
    broken.refresh_from_db()
    assert broken.state == State.PENDING
    assert reconcile() == {"paid": 1}


@pytest.mark.parametrize(
    ("change", "problem"),
    [({"amount": 2000}, "another amount"), ({"order_number": "OTHER"}, "another order")],
)
def test_an_answer_that_does_not_match_is_never_paid(
    shop: list[str], fake: FakeSatim, change: dict[str, Any], problem: str
) -> None:
    payment = new_payment()
    fake.pay(payment.order_id or "")
    Payment.objects.filter(pk=payment.pk).update(**change)
    payment.sync()
    assert payment.state == State.PENDING
    assert problem in payment.problem
    assert shop == []


def test_answers_that_contradict_a_paid_payment(
    shop: list[str], fake: FakeSatim, satim: SatimClient
) -> None:
    payment = paid_payment(fake)
    answer = satim.confirm(payment.order_id or "")
    for status in (OrderStatus.DECLINED, OrderStatus.REGISTERED, None):
        wrong = dataclasses.replace(answer, status=status)
        payment._change(lambda locked, wrong=wrong: locked._apply(wrong))  # type: ignore[misc]
        assert payment.state == State.PAID
        assert payment.problem
    payment.sync()
    assert payment.problem == ""
    assert shop == ["paid"]


def test_cancelled_at_satim_after_being_paid(
    shop: list[str], fake: FakeSatim, satim: SatimClient
) -> None:
    payment = paid_payment(fake)
    answer = dataclasses.replace(satim.confirm(payment.order_id or ""), status=OrderStatus.REVERSED)
    payment._change(lambda locked: locked._apply(answer))
    assert (payment.state, payment.amount_left) == (State.REFUNDED, Decimal(0))
    assert shop == ["paid", "refunded"]


# Refunds


def test_refunds(shop: list[str], fake: FakeSatim) -> None:
    payment = paid_payment(fake)
    with pytest.raises(RefundError, match=r"Only 1500.00 DZD"):
        payment.refund(1501)
    payment.refund(500)
    assert (payment.state, payment.amount_left) == (State.PARTIALLY_REFUNDED, Decimal(1000))
    payment.sync()
    payment.refund()
    assert (payment.state, payment.amount_left) == (State.REFUNDED, Decimal(0))
    with pytest.raises(RefundError, match="nothing left"):
        payment.refund()
    assert [refund.amount for refund in payment.refunds.all()] == [500, 1000]
    assert {refund.state for refund in payment.refunds.all()} == {"done"}
    assert shop == ["paid", "refunded", "refunded"]


def test_a_refund_from_an_old_page_is_refused(shop: list[str], fake: FakeSatim) -> None:
    payment = paid_payment(fake)
    same = Payment.objects.get(pk=payment.pk)
    payment.refund(500)
    with pytest.raises(RefundError, match="in the meantime"):
        same.refund(500)
    assert payment.refunds.count() == 1


def test_an_unpaid_payment_has_nothing_to_refund(shop: list[str]) -> None:
    with pytest.raises(RefundError):
        new_payment().refund()


def test_a_refund_that_satim_refuses(shop: list[str], fake: FakeSatim, satim: SatimClient) -> None:
    payment = paid_payment(fake)
    satim.refund(payment.order_id or "", 1000)  # made elsewhere, we do not know yet
    with pytest.raises(SatimApiError):
        payment.refund(600)
    assert payment.refunds.get().state == Refund.State.REFUSED
    payment.sync()
    assert payment.amount_left == 500
    assert [r.note for r in payment.refunds.filter(state="done")] == ["Made at SATIM"]


def test_a_refund_whose_answer_was_lost(shop: list[str], fake: FakeSatim, line: Line) -> None:
    payment = paid_payment(fake)
    line.loses_answers = True
    with pytest.raises(SatimConnectionError):
        payment.refund(500)
    line.loses_answers = False
    refund = payment.refunds.get()
    assert refund.state == Refund.State.SENT
    with pytest.raises(RefundError, match="settle it first"):
        payment.refund(500)
    payment.sync()  # SATIM did it: the answer now says so
    refund.refresh_from_db()
    assert refund.state == Refund.State.DONE
    assert payment.amount_left == 1000
    refund.settle(done=True)  # too late, and harmless
    payment.refresh_from_db()
    assert payment.amount_left == 1000


def test_a_refund_that_never_reached_satim(shop: list[str], fake: FakeSatim, line: Line) -> None:
    payment = paid_payment(fake)
    line.is_cut = True
    with pytest.raises(SatimConnectionError):
        payment.refund()
    line.is_cut = False
    payment.sync()
    refund = payment.refunds.get()
    assert refund.state == Refund.State.SENT
    refund.settle(done=False)
    payment.refund()
    assert payment.state == State.REFUNDED


def test_refunded_before_the_shop_knew(
    shop: list[str], fake: FakeSatim, satim: SatimClient
) -> None:
    full, partial = new_payment(), new_payment()
    for payment, amount in ((full, 1500), (partial, 500)):
        fake.pay(payment.order_id or "")
        satim.refund(payment.order_id or "", amount)
    full.sync()
    assert (full.state, shop) == (State.REFUNDED, ["refunded"])
    partial.sync()
    assert partial.state == State.PARTIALLY_REFUNDED
    assert shop == ["refunded", "paid", "refunded"]


@pytest.mark.django_db(transaction=True)
def test_a_refund_refuses_to_run_in_a_transaction(shop: list[str], fake: FakeSatim) -> None:
    payment = paid_payment(fake)
    with pytest.raises(RuntimeError, match="durable"), transaction.atomic():
        payment.refund()
    payment.refund()
    assert payment.state == State.REFUNDED


@pytest.mark.django_db(transaction=True)
def test_the_admin_refunds_with_atomic_requests(
    shop: list[str], fake: FakeSatim, admin_client: Client, monkeypatch: pytest.MonkeyPatch
) -> None:
    payment = paid_payment(fake)
    monkeypatch.setitem(connection.settings_dict, "ATOMIC_REQUESTS", True)
    admin_client.post(reverse("admin:satim_payment_manage", args=[payment.pk]), REFUND_500)
    payment.refresh_from_db()
    assert payment.amount_left == 1000


# Several processes at once: SQLite has no row locks, so this needs PostgreSQL


def at_the_same_time(count: int, action: Callable[[], object]) -> list[BaseException | None]:
    results: list[BaseException | None] = []
    barrier = threading.Barrier(count)

    def run() -> None:
        try:
            barrier.wait(timeout=10)
            action()
            results.append(None)
        except Exception as error:
            results.append(error)
        finally:
            connection.close()

    threads = [threading.Thread(target=run) for _ in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    return results


needs_locks = pytest.mark.skipif(connection.vendor != "postgresql", reason="needs PostgreSQL")


@needs_locks
@pytest.mark.django_db(transaction=True)
def test_eight_checks_at_once_deliver_once(shop: list[str], fake: FakeSatim) -> None:
    payment = new_payment()
    fake.pay(payment.order_id or "")
    errors = at_the_same_time(8, lambda: Payment.objects.get(pk=payment.pk).sync())
    assert errors == [None] * 8
    assert shop == ["paid"]


@needs_locks
@pytest.mark.django_db(transaction=True)
def test_eight_refunds_at_once_refund_once(
    shop: list[str], fake: FakeSatim, satim: SatimClient
) -> None:
    payment = paid_payment(fake)
    errors = at_the_same_time(8, lambda: Payment.objects.get(pk=payment.pk).refund())
    assert errors.count(None) == 1
    assert sum(isinstance(error, RefundError) for error in errors) == 7
    assert satim.confirm(payment.order_id or "").deposited_amount == 0
    assert shop == ["paid", "refunded"]


# The command


def run(*args: str) -> str:
    output = StringIO()
    call_command("satim_reconcile", *args, stdout=output)
    return output.getvalue().strip()


def test_reconcile_command(shop: list[str], fake: FakeSatim) -> None:
    assert run() == "Nothing to check"
    paid = new_payment()
    new_payment()
    fake.pay(paid.order_id or "")
    assert run() == "1 paid, 1 pending"
    with pytest.raises(CommandError, match="at least 1 second"):
        run("--every", "0")


def test_reconcile_stops_when_satim_is_down(shop: list[str], line: Line) -> None:
    payments = [new_payment() for _ in range(5)]
    line.is_cut = True
    with pytest.raises(CommandError, match="does not answer"):
        run()
    assert Payment.objects.exclude(checked_at=None).count() == 3
    assert Payment.objects.filter(state=State.PENDING).count() == len(payments)
