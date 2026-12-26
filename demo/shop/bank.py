"""The fake SATIM server of the demo. It lives in the same process as the shop.

The shop calls it in memory. Visitors only get its payment page: if they could call its API,
anyone could use the demo to redirect people to another site.
"""

import logging
import threading
import time
from collections.abc import Iterable
from urllib.parse import urlsplit
from wsgiref.types import StartResponse, WSGIEnvironment

import httpx
from django.conf import settings
from django.db import close_old_connections

from satim import SatimClient, SatimError
from satim.django.models import reconcile
from satim.fake import FakeSatim

logger = logging.getLogger("satim")

PREFIX = "/bank"
PAYMENT_PAGE = f"{PREFIX}/payment/page"

fake = FakeSatim(username="demo", password="demo", timeout=10 * 60)


def mounted(environ: WSGIEnvironment, start_response: StartResponse) -> Iterable[bytes]:
    """The fake server under `/bank`, at the public address of the demo."""
    public = urlsplit(settings.DEMO_URL)
    environ["wsgi.url_scheme"], environ["HTTP_HOST"] = public.scheme, public.netloc
    environ["SCRIPT_NAME"] = environ.get("SCRIPT_NAME", "") + PREFIX
    environ["PATH_INFO"] = environ["PATH_INFO"].removeprefix(PREFIX)
    return fake(environ, start_response)


def client() -> SatimClient:
    return SatimClient(
        username="demo",
        password="demo",
        terminal_id="E000000001",
        base_url=f"{settings.DEMO_URL}{PREFIX}/payment/rest",
        http_client=httpx.Client(transport=httpx.WSGITransport(app=mounted)),
    )


def reconcile_forever(pause: float = 10) -> None:
    """A real shop runs `manage.py satim_reconcile --every 60` in its own process instead."""

    def run() -> None:
        while True:
            time.sleep(pause)
            close_old_connections()
            try:
                reconcile()
            except SatimError:
                pass  # already in the logs
            except Exception:  # this thread must never stop
                logger.exception("reconcile failed")

    threading.Thread(target=run, name="reconcile", daemon=True).start()
