"""Sent once per change, with `payment`, while the payment is locked in a transaction.

Do your own database work directly in the receiver: it is saved together with the payment, or
not at all. If the receiver raises, the payment keeps its old state and is tried again later.
Use `transaction.on_commit()` for the rest: e-mails, tasks, calls to other services.
"""

from django.dispatch import Signal

payment_paid = Signal()
"""The money was taken: deliver the order."""

payment_failed = Signal()
"""Refused or expired: the customer may try again with a new payment."""

payment_refunded = Signal()
"""Some or all of the money went back: compare `refunded_amount` with `amount`."""
