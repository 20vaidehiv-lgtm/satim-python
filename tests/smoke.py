"""Checks a built package, installed alone: nothing forgotten in it, and a payment works."""

import importlib.resources
from datetime import UTC, datetime

import satim.fastapi
import satim.flask
from satim import SatimClient
from satim.fake import FakeSatim
from satim.receipts import Receipt

with FakeSatim() as fake, SatimClient(**fake.settings) as client:
    order = client.register(order_number="A1", amount=1500, return_url="https://shop.test/return")
    fake.pay(order.order_id)
    payment = client.confirm(order.order_id)

assert payment.is_paid
receipt = Receipt.of(payment, merchant="Shop", paid_at=datetime.now(UTC), language="ar")
assert receipt.pdf().startswith(b"%PDF")

django = importlib.resources.files("satim") / "django"
for name in ("templates/satim/result.html", "static/satim/satim.css", "migrations/0001_initial.py"):
    assert (django / name).is_file(), name
print(f"satim-python {satim.__version__} works")
