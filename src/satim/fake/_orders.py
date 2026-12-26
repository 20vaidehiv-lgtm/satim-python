"""The orders of the fake server and what can happen to them."""

import secrets
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from urllib.parse import urlencode, urlsplit, urlunsplit

from satim.models import OrderStatus


@dataclass(frozen=True, slots=True)
class Outcome:
    """How a payment ended. The codes are only plausible: SATIM's full list is not public."""

    response_code: str
    action_code: int
    messages: dict[str, str]


ACCEPTED = Outcome(
    "00",
    0,
    {
        "EN": "Your payment was accepted",
        "FR": "Votre paiement a été accepté",
        "AR": "تم قبول الدفع",
    },
)
NOT_PAID = Outcome("", -100, {"EN": "", "FR": "", "AR": ""})
EXPIRED = Outcome(
    "",
    -2007,
    {
        "EN": "The time to pay is over",
        "FR": "Le délai de paiement est dépassé",
        "AR": "انتهت مهلة الدفع",
    },
)
CANCELLED = Outcome(
    "",
    -1,
    {
        "EN": "Payment cancelled: the shop did not confirm it in time",
        "FR": "Paiement annulé : la boutique ne l'a pas confirmé à temps",
        "AR": "تم إلغاء الدفع: لم يؤكده المتجر في الوقت المحدد",
    },
)


class Refusal(Enum):
    """Why the bank refuses a payment."""

    INSUFFICIENT_FUNDS = Outcome(
        "51",
        116,
        {
            "EN": "Insufficient balance",
            "FR": "Solde insuffisant",
            "AR": "الرصيد غير كاف",
        },
    )
    LIMIT_EXCEEDED = Outcome(
        "61",
        121,
        {
            "EN": "Card limit exceeded",
            "FR": "Plafond de la carte dépassé",
            "AR": "تم تجاوز سقف البطاقة",
        },
    )
    EXPIRED_CARD = Outcome(
        "54",
        101,
        {
            "EN": "Expired card",
            "FR": "Carte expirée",
            "AR": "البطاقة منتهية الصلاحية",
        },
    )
    BLOCKED_CARD = Outcome(
        "62",
        104,
        {
            "EN": "Blocked card",
            "FR": "Carte bloquée",
            "AR": "البطاقة محظورة",
        },
    )
    WRONG_PASSWORD = Outcome(
        "55",
        117,
        {
            "EN": "Wrong password",
            "FR": "Mot de passe incorrect",
            "AR": "كلمة السر خاطئة",
        },
    )


@dataclass(slots=True, kw_only=True)
class Order:
    order_id: str
    order_number: str
    centimes: int
    return_url: str
    fail_url: str
    language: str
    description: str
    params: dict[str, str]
    created_at: float
    status: OrderStatus = OrderStatus.REGISTERED
    outcome: Outcome = NOT_PAID
    finished_at: float | None = None
    confirmed: bool = False
    refunded_centimes: int = 0
    approval_code: str = field(default_factory=lambda: f"{secrets.randbelow(10**6):06}")

    @property
    def is_open(self) -> bool:
        return self.status is OrderStatus.REGISTERED

    @property
    def was_paid(self) -> bool:
        return self.status in (OrderStatus.PAID, OrderStatus.REFUNDED)

    @property
    def return_address(self) -> str:
        """Where the browser goes at the end. SATIM adds the order id to the shop's address."""
        parts = urlsplit(self.return_url if self.was_paid else self.fail_url)
        added = urlencode({"orderId": self.order_id, "lang": self.language.lower()})
        query = f"{parts.query}&{added}" if parts.query else added
        return urlunsplit(parts._replace(query=query))


class OrderBook:
    """All the orders, in memory. They are lost when the server stops."""

    def __init__(self, *, timeout: float, clock: Callable[[], float]) -> None:
        self.timeout = timeout
        self._clock = clock
        self._orders: dict[str, Order] = {}
        self._numbers: set[str] = set()
        self._lock = threading.RLock()

    def all(self) -> list[Order]:
        with self._lock:
            for order in self._orders.values():
                self._apply_timeout(order)
            return list(self._orders.values())

    def find(self, order_id: str) -> Order | None:
        with self._lock:
            order = self._orders.get(order_id)
            if order is not None:
                self._apply_timeout(order)
            return order

    def add(
        self,
        *,
        order_number: str,
        centimes: int,
        return_url: str,
        fail_url: str,
        language: str,
        description: str,
        params: dict[str, str],
    ) -> Order | None:
        """Returns `None` if the order number was already used."""
        with self._lock:
            if order_number in self._numbers:
                return None
            order = Order(
                order_id=secrets.token_hex(10),
                order_number=order_number,
                centimes=centimes,
                return_url=return_url,
                fail_url=fail_url,
                language=language,
                description=description,
                params=params,
                created_at=self._clock(),
            )
            self._numbers.add(order_number)
            self._orders[order.order_id] = order
            return order

    def finish(self, order_id: str, status: OrderStatus, outcome: Outcome) -> Order:
        """Pay or refuse an order that is still open."""
        with self._lock:
            order = self._open_order(order_id)
            self._close(order, status, outcome)
            return order

    def expire(self, order_id: str) -> None:
        """Act as if the timeout had passed."""
        with self._lock:
            order = self._existing(order_id)
            if not self._time_out(order):
                raise ValueError(f"order {order_id} is already finished ({order.status.name})")

    def confirm(self, order_id: str) -> Order | None:
        with self._lock:
            order = self.find(order_id)
            if order is not None and order.status is OrderStatus.PAID:
                order.confirmed = True
            return order

    def refund(self, order: Order, centimes: int) -> bool:
        """Returns `False` if it is more than what is left."""
        with self._lock:
            if centimes > order.centimes - order.refunded_centimes:
                return False
            order.refunded_centimes += centimes
            order.status = OrderStatus.REFUNDED
            return True

    def _existing(self, order_id: str) -> Order:
        order = self.find(order_id)
        if order is None:
            raise ValueError(f"unknown order: {order_id}")
        return order

    def _open_order(self, order_id: str) -> Order:
        order = self._existing(order_id)
        if not order.is_open:
            raise ValueError(f"order {order_id} is already finished ({order.status.name})")
        return order

    def _close(self, order: Order, status: OrderStatus, outcome: Outcome) -> None:
        order.status = status
        order.outcome = outcome
        order.finished_at = self._clock()

    def _apply_timeout(self, order: Order) -> None:
        since = order.created_at if order.finished_at is None else order.finished_at
        if self._clock() - since >= self.timeout:
            self._time_out(order)

    def _time_out(self, order: Order) -> bool:
        if order.is_open:
            self._close(order, OrderStatus.DECLINED, EXPIRED)
            return True
        if order.status is OrderStatus.PAID and not order.confirmed:
            self._close(order, OrderStatus.REVERSED, CANCELLED)
            return True
        return False
