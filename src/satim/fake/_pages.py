"""The web pages of the fake server.

They never ask for a card number and do not copy SATIM's design, so that nobody can take them
for the real payment page.
"""

from collections.abc import Sequence
from html import escape
from string import Template

from satim.fake._orders import Order, Refusal
from satim.models import OrderStatus
from satim.money import from_centimes

_PAGE = Template("""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>$title</title>
<link rel="icon" href="data:,">
<style>
:root { color-scheme: light dark; }
body { font: 16px/1.5 system-ui, sans-serif; max-width: 46rem; margin: 0 auto; padding: 1rem; }
.fake { background: #ffd60a; color: #000; padding: .5rem 1rem; border-radius: .5rem; }
.amount { font-size: 2rem; font-weight: 700; margin: .5rem 0; }
form { border: 1px solid #8888; border-radius: .5rem; padding: 1rem; margin: 1rem 0; }
button, select { font: inherit; padding: .5rem 1rem; }
.table { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; }
th, td { border-bottom: 1px solid #8888; padding: .4rem .6rem; text-align: left; }
code { overflow-wrap: anywhere; }
</style>
</head>
<body>
<p class="fake"><strong>Fake SATIM server.</strong> For tests only: no bank, no card, no money.</p>
$body
</body>
</html>
""")

_REASONS = {reason.name.lower(): reason for reason in Refusal}


def reason_named(name: str) -> Refusal | None:
    return _REASONS.get(name)


def payment_page(order: Order, action_url: str) -> str:
    options = "".join(
        f'<option value="{name}">{escape(reason.value.messages["EN"])}</option>'
        for name, reason in _REASONS.items()
    )
    start = (
        f'<form method="post" action="{escape(action_url)}">'
        f'<input type="hidden" name="mdOrder" value="{escape(order.order_id)}">'
    )
    body = f"""<h1>Choose how this payment ends</h1>
<p>Order <strong>{escape(order.order_number)}</strong> {escape(order.description)}</p>
<p class="amount">{_dinars(order)}</p>
{start}
<button name="action" value="pay">Pay</button>
<p>The payment is accepted and the customer goes back to the shop.</p>
</form>
{start}
<label>Reason <select name="reason">{options}</select></label>
<button name="action" value="refuse">Refuse</button>
<p>The bank refuses the payment and the customer goes back to the shop.</p>
</form>
{start}
<button name="action" value="pay_and_leave">Pay, then close the page</button>
<p>The money is taken but the customer never goes back to the shop.</p>
</form>
{start}
<button name="action" value="leave">Leave without paying</button>
<p>The customer closes the page. The shop hears nothing.</p>
</form>"""
    return _page("Fake payment", body)


def message_page(title: str, text: str) -> str:
    return _page(title, f"<h1>{escape(title)}</h1>\n<p>{escape(text)}</p>")


def home_page(settings: dict[str, str], orders: Sequence[Order], page_path: str) -> str:
    rows = "".join(
        f"<tr><td>{escape(order.order_number)}</td><td>{_dinars(order)}</td>"
        f"<td>{_state(order)}</td><td>{_link(order, page_path)}</td></tr>"
        for order in reversed(orders)
    )
    table = (
        '<div class="table"><table><tr><th>Order</th><th>Amount</th><th>State</th><th></th></tr>'
        f"{rows}</table></div>"
        if rows
        else "<p>No order yet.</p>"
    )
    lines = "".join(
        f"<li>{escape(name)}: <code>{escape(value)}</code></li>" for name, value in settings.items()
    )
    body = f"<h1>Connect your app</h1>\n<ul>{lines}</ul>\n<h2>Orders</h2>\n{table}"
    return _page("Fake SATIM server", body)


def _page(title: str, body: str) -> str:
    return _PAGE.substitute(title=escape(title), body=body)


def _dinars(order: Order) -> str:
    return f"{from_centimes(order.centimes):,.2f} DZD".replace(",", " ")


def _state(order: Order) -> str:
    if order.status is OrderStatus.PAID:
        return "paid, confirmed" if order.confirmed else "paid, <strong>not confirmed yet</strong>"
    if order.status is OrderStatus.REFUNDED:
        return f"refunded: {from_centimes(order.refunded_centimes):,.2f} DZD".replace(",", " ")
    if order.is_open:
        return "waiting for the customer"
    return f"not paid: {escape(order.outcome.messages['EN'])}"


def _link(order: Order, page_path: str) -> str:
    if not order.is_open:
        return ""
    return f'<a href="{escape(page_path)}?mdOrder={escape(order.order_id)}">Payment page</a>'
