from collections.abc import Iterator

import httpx
import pytest
from pytest_django.fixtures import SettingsWrapper

from satim import SatimClient
from satim.django.signals import payment_failed, payment_paid, payment_refunded
from satim.fake import FakeSatim


class Line(httpx.BaseTransport):
    """The connection to the fake server. It can break before or after a call goes through."""

    def __init__(self, fake: FakeSatim) -> None:
        self._server = httpx.WSGITransport(app=fake)
        self.is_cut = False
        self.loses_answers = False

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        if self.is_cut:
            raise httpx.ConnectError("no network")
        response = self._server.handle_request(request)
        if self.loses_answers:
            raise httpx.ReadTimeout("too slow")
        return response


@pytest.fixture
def fake() -> FakeSatim:
    return FakeSatim()


@pytest.fixture
def line(fake: FakeSatim) -> Line:
    return Line(fake)


@pytest.fixture
def satim(line: Line) -> SatimClient:
    return SatimClient(
        username="fake",
        password="fake",
        terminal_id="E000000001",
        base_url="http://satim.test/payment/rest",
        http_client=httpx.Client(transport=line),
    )


@pytest.fixture
def shop(settings: SettingsWrapper, satim: SatimClient, db: None) -> Iterator[list[str]]:
    """A Django shop connected to the fake server. Returns the signals it received."""
    settings.SATIM = {**settings.SATIM, "CLIENT": lambda: satim}
    received: list[str] = []

    def on_paid(**kwargs: object) -> None:
        received.append("paid")

    def on_failed(**kwargs: object) -> None:
        received.append("failed")

    def on_refunded(**kwargs: object) -> None:
        received.append("refunded")

    payment_paid.connect(on_paid)
    payment_failed.connect(on_failed)
    payment_refunded.connect(on_refunded)
    yield received
    payment_paid.disconnect(on_paid)
    payment_failed.disconnect(on_failed)
    payment_refunded.disconnect(on_refunded)
