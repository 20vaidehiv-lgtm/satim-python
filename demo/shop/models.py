import secrets
import uuid

from django.db import models
from django.urls import reverse
from django.utils import timezone

from satim.django.models import Payment
from shop.screenings import SCREENINGS, Screening


def new_ticket_code() -> str:
    return secrets.token_hex(4).upper()


class Order(models.Model):
    class State(models.TextChoices):
        WAITING = "waiting"
        PAID = "paid"
        REFUSED = "refused"
        CANCELLED = "cancelled"

    token = models.UUIDField(default=uuid.uuid4, unique=True)
    screening_slug = models.CharField(max_length=20)
    seats = models.PositiveSmallIntegerField(default=1)
    amount = models.PositiveIntegerField()
    state = models.CharField(max_length=10, choices=State.choices, default=State.WAITING)
    ticket_code = models.CharField(max_length=8, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self) -> str:
        return str(self.token)

    def get_absolute_url(self) -> str:
        return reverse("order", args=[self.token])

    @property
    def screening(self) -> Screening:
        return SCREENINGS[self.screening_slug]

    @property
    def payment(self) -> Payment | None:
        return Payment.objects.filter(reference=str(self.token)).first()
