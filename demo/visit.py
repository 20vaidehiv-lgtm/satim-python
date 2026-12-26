"""Visit a running demo like a customer, then like the staff, and stop at the first problem.

Start the demo with `CAPTCHA_TEST_MODE=1`, then: `python demo/visit.py http://127.0.0.1:8000`
"""

import re
import sys
import time
from html import unescape

import httpx


def expect(text: str, answer: httpx.Response) -> str:
    page = unescape(answer.text)
    if answer.status_code != 200 or text not in page:
        sys.exit(f"{answer.url} answered {answer.status_code}, without {text!r}:\n{page[:3000]}")
    return page


def find(pattern: str, page: str) -> str:
    match = re.search(pattern, page)
    if match is None:
        sys.exit(f"{pattern!r} not found in:\n{page[:3000]}")
    return match[1]


def send(browser: httpx.Client, url: str, page: str, **fields: str) -> httpx.Response:
    fields["csrfmiddlewaretoken"] = find(r'name="csrfmiddlewaretoken" value="([^"]+)"', page)
    return browser.post(url, data=fields, headers={"Referer": str(browser.base_url)})


def buy(browser: httpx.Client, action: str, seats: str = "2") -> httpx.Response:
    url = "/buy/last-tram/"
    page = expect("3020", browser.get(url))
    captcha = {"captcha_0": find(r'name="captcha_0" value="(\w+)"', page), "captcha_1": "PASSED"}
    bank = send(browser, url, page, seats=seats, accept_terms="on", **captcha)
    order_id = find(r'name="mdOrder" value="([^"]+)"', expect("Pay, then close the page", bank))
    return browser.post("/bank/payment/page", data={"mdOrder": order_id, "action": action})


def main(url: str) -> None:
    with httpx.Client(base_url=url, follow_redirects=True, timeout=10) as browser:
        page = expect("Le dernier tram", browser.get("/"))
        for style in re.findall(r'(?:href|src)="(/static/[^"]+)"', page):
            expect("", browser.get(style))
        expect("", browser.get("/static/fonts/Tajawal-Regular.ttf"))
        expect("الترام الأخير", send(browser, "/i18n/setlang/", page, language="ar"))
        page = expect("The last tram", send(browser, "/i18n/setlang/", page, language="en"))
        print("home page in three languages: ok")

        for path in ("/bank/", "/bank/payment/rest/register.do"):
            if browser.get(path).status_code != 404:
                sys.exit(f"{path} must not be public")
        print("the API of the fake bank is not public: ok")

        page = expect("Payment refused", buy(browser, "refuse"))
        expect("Try again", browser.get(find(r'href="(/orders/[^"]+)"', page)))
        print("refused payment: ok")

        page = expect("1,200.00", buy(browser, "pay"))
        expect("Payment accepted", httpx.Response(200, text=page))
        pdf = browser.get(find(r'href="([^"]+receipt\.pdf)"', page))
        if not pdf.content.startswith(b"%PDF"):
            sys.exit("the receipt is not a PDF")
        ticket = find(r'href="(/orders/[^"]+)"', page)
        page = expect("Your ticket", browser.get(ticket))
        print("paid, receipt and ticket: ok")

        manage = find(r'href="(/admin/satim/[^"]+)"', page)
        login = browser.get(manage)
        page = send(
            browser, str(login.url), login.text, username="demo", password="demo", next=manage
        )
        page = expect("1200.00 at most", page)
        refund = {"action": "refund", "amount": "600", "left": "1200.00"}
        expect("Partially refunded", send(browser, manage, page, **refund))
        page = expect("Partially refunded", browser.get(ticket))
        page = expect("600.00 at most", browser.get(manage))
        send(browser, manage, page, **refund | {"left": "600.00"})
        expect("Ticket cancelled and refunded", browser.get(ticket))
        for path in ("/admin/auth/user/", "/admin/satim/payment/add/"):
            if browser.get(path).status_code != 403:
                sys.exit(f"{path} must be closed to the demo account")
        print("refunds and staff rights: ok")

        expect("Paid, and the page is closed", buy(browser, "pay_and_leave", seats="4"))
        payments = browser.get("/admin/satim/payment/")
        newest = find(r'href="/admin/satim/payment/(\d+)/change/', payments.text)
        page = expect("orders", browser.get(f"/admin/satim/payment/{newest}/change/"))
        order = find(r"(/orders/[0-9a-f-]{36}/)", page)
        for _ in range(20):
            page = browser.get(order).text
            if "Your ticket" in page:
                break
            time.sleep(1)
        expect("Your ticket", browser.get(order))
        print("paid, then closed the page: the shop found it alone: ok")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000")
