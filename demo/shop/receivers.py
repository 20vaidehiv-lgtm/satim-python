"""What the shop does when a payment changes. Each signal arrives once, in a transaction."""

from django.dispatch import receiver

from satim.django.models import Payment
from satim.django.signals import payment_failed, payment_paid, payment_refunded
from shop.models import Order, new_ticket_code


@receiver(payment_paid)
def issue_ticket(payment: Payment, **kwargs: object) -> None:
    Order.objects.filter(token=payment.reference, ticket_code="").update(
        state=Order.State.PAID, ticket_code=new_ticket_code()
    )


@receiver(payment_failed)
def mark_as_refused(payment: Payment, **kwargs: object) -> None:
    waiting = Order.objects.filter(token=payment.reference, state=Order.State.WAITING)
    waiting.update(state=Order.State.REFUSED)


@receiver(payment_refunded)
def cancel_ticket(payment: Payment, **kwargs: object) -> None:
    if payment.state == Payment.State.REFUNDED:
        Order.objects.filter(token=payment.reference).update(state=Order.State.CANCELLED)
