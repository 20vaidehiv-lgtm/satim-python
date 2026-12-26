# Demo shop

A small cinema, **Ciné Jasmin**, that sells tickets with the package. The fake SATIM server runs inside the shop, so you need no account and no money moves.

**Online: <https://satim-demo.onrender.com>.** It sleeps when nobody visits it, so the first page can take a minute. Everything is erased when it sleeps.

## Run it yourself

From the root of the repository, with [uv](https://docs.astral.sh/uv/):

```bash
uv run --no-dev --group demo python demo/manage.py demo
```

or with Docker:

```bash
docker build -f demo/Dockerfile -t satim-demo .
docker run -p 8000:8000 satim-demo
```

Then open <http://127.0.0.1:8000>.

## What to try

1. Buy a ticket and choose **Pay**: receipt, PDF, ticket.
2. Buy another one and choose **Refuse**, with a reason.
3. Choose **Pay, then close the page**, and open the payment in the admin: the shop finds it alone in ten seconds.
4. Open the [admin](http://127.0.0.1:8000/admin/) with `demo` / `demo` and refund a payment: the ticket is cancelled.
5. Do it again in Arabic.

## Where to look

| File | What it shows |
|---|---|
| [`shop/views.py`](shop/views.py) | Start a payment |
| [`shop/receivers.py`](shop/receivers.py) | Deliver once, cancel after a refund |
| [`shop/forms.py`](shop/forms.py) | The checkout form with a captcha |
| [`shop/templates/satim/base.html`](shop/templates/satim/base.html) | The pages of the package in the design of the shop |
| [`shop/bank.py`](shop/bank.py) | The fake server in the same process: **only for a demo** |

## Put it online

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/aachraf94/satim-python)

This button uses [`render.yaml`](../render.yaml) and the free plan of Render: the demo sleeps after 15 minutes without a visitor, and the next one waits about a minute.

Any other host that runs a Docker image will do, with one instance only: the fake bank keeps its orders in memory. Everything is erased at each restart.

| Variable | |
|---|---|
| `DEMO_URL` | The public address, such as `https://demo.example.com` |
| `SECRET_KEY` | Optional: a new one is made at each start |
| `PORT` | `8000` by default |

`python demo/visit.py URL` plays a whole visit against a demo started with `CAPTCHA_TEST_MODE=1`. Never use that variable online.
