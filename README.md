# satim-python

Accept **CIB** and **Edahabia** card payments in any Python app through SATIM, the Algerian payment gateway.

[Version française](README.fr.md)

> **Alpha, tested on a simulator only.** We have no SATIM account: the code follows public documentation and has never talked to the real gateway. It is not on PyPI yet.

## Try it in two minutes

You need [uv](https://docs.astral.sh/uv/), but no SATIM account.

```bash
uv sync
uv run python -m satim.fake              # first terminal: the fake SATIM server
uv run python examples/quickstart.py     # second terminal: a payment from start to end
```

Open the address it prints and choose how the payment ends: accepted, refused, abandoned, or paid by a customer who never comes back.

Or start a whole [demo shop](demo/README.md), with receipts, refunds and an admin, on <http://127.0.0.1:8000>:

```bash
uv run --no-dev --group demo python demo/manage.py demo
```

## Use it

```python
from satim import SatimClient

satim = SatimClient(
    username="fake",
    password="fake",
    terminal_id="E000000001",
    base_url="http://127.0.0.1:8765/payment/rest",
)

order = satim.register(order_number="CMD0001", amount=1500, return_url="https://shop.dz/return")
# Save order.order_id, then send the customer to order.form_url

payment = satim.confirm(order.order_id)
if payment.is_paid and payment.amount == 1500:
    ...  # Deliver the order, once
```

- **Amounts are in dinars**, as `int` or `Decimal`. A `float` is refused.
- **Never trust the return page.** The customer can open its address without paying: only `confirm()` tells the truth.
- **Confirm the customers who never come back too.** SATIM does not call your app, and it cancels a payment that nobody confirms.
- **`satim.status(order_id)`** reads a payment without confirming it, and **`satim.refund(order_id, 500)`** gives money back.
- **Keep one language.** `language="ar"`, `"fr"` (the default) or `"en"` goes in the client, or in each call: the same for `register` and `confirm`.
- **Async:** `AsyncSatimClient` has the same calls, with `await`.

A refused card is a normal result: `payment.is_refused`, with SATIM's text for the customer in `payment.message`. Real problems raise a `SatimError`:

| Error | Meaning |
|---|---|
| `SatimValidationError` | Wrong data. Nothing was sent. |
| `SatimApiError` | SATIM refused the call. See `code` and `message`. |
| `SatimConnectionError` | No answer. The call may still have gone through: check the payment before you repeat a refund. |
| `SatimResponseError` | An answer we cannot read. Same advice. |

## Test your own app

The fake server also runs inside your tests, on a free port:

```python
from satim import SatimClient
from satim.fake import FakeSatim


def test_payment():
    with FakeSatim() as fake, SatimClient(**fake.settings) as satim:
        order = satim.register(order_number="A1", amount=1500, return_url="https://shop.dz/return")
        fake.pay(order.order_id)  # or fake.refuse(...), or fake.expire(...)
        assert satim.confirm(order.order_id).is_paid
```

## Django

```python
from satim.django.models import Payment
from satim.django.signals import payment_paid


def pay(request, order):
    payment = Payment.objects.start(request=request, amount=order.total, reference=str(order.pk))
    return redirect(payment.form_url)


@receiver(payment_paid)  # sent once, when SATIM says that the money was taken
def deliver(payment, **kwargs):
    Order.objects.filter(pk=payment.reference).update(is_paid=True)
```

You also get the result page with its receipt (print, PDF, e-mail) in Arabic, French and English, an admin that searches and refunds payments, and `manage.py satim_reconcile` for the customers who never come back. See the [Django guide](docs/django.md).

## FastAPI and Flask

```python
from satim.fastapi import satim_router  # or: from satim.flask import satim_blueprint

app.include_router(satim_router(satim, merchant="My shop", on_result=on_result), prefix="/payments")
```

These routes receive the customer, ask SATIM for the result, call your `on_result(payment)` and show the receipt with its PDF. See the [guide](docs/fastapi-and-flask.md) and the [examples](examples).

## With a real account

Use your own credentials and one of `CERTIFICATION_URL` (the default), `STAGING_URL` or `PRODUCTION_URL` as `base_url`. Public sources disagree on some addresses, so compare them with the guide SATIM gave you. You can change them all:

```python
from satim import Endpoints, SatimClient

SatimClient(..., base_url="https://...", endpoints=Endpoints(confirm="/confirmOrder.do"))
```

The money goes from SATIM to the merchant. This package never holds money and never sees card numbers: the customer enters them on SATIM's page.

## Roadmap

- [x] Project setup
- [x] Core client, sync and async
- [x] Fake SATIM server
- [x] Django: payment model, admin, return pages, receipt, command that re-checks unfinished payments
- [x] [Demo shop](demo/README.md), to run on your computer
- [x] FastAPI and Flask
- [ ] First release on PyPI

## Development

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

What we know about the SATIM API, and what is still uncertain, is in [docs/satim-api.md](docs/satim-api.md).

## Disclaimer

This is an independent project. It is not affiliated with, endorsed by or certified by SATIM or GIE Monétique. Each merchant still has to pass the official tests before going live.

## License

[MIT](LICENSE)
