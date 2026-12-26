"""Ready-made Flask routes: the page where the customer comes back, and the PDF receipt."""

import logging
from collections.abc import Callable

from flask import Blueprint, abort, make_response, request
from flask.typing import ResponseReturnValue
from werkzeug.exceptions import HTTPException

from satim import _web
from satim._api import Language
from satim.client import SatimClient
from satim.errors import SatimError
from satim.models import Payment

__all__ = ["OnResult", "satim_blueprint"]

logger = logging.getLogger("satim")

OnResult = Callable[[Payment], ResponseReturnValue | None]


def satim_blueprint(
    satim: SatimClient, *, on_result: OnResult, merchant: str, language: Language = "fr"
) -> Blueprint:
    """Two routes: `satim.result`, the `return_url` of your orders, and `satim.receipt`.

    `on_result` gets each finished payment: paid, refused or refunded. It can be called several
    times for the same one, so it must deliver only once, and only if the amount is right. It may
    return a response, such as a redirection, that replaces the ready-made page.
    """
    blueprint = Blueprint("satim", __name__)

    def asked() -> tuple[str, Language]:
        order_id = request.args.get("orderId", "")
        if not 0 < len(order_id) <= 64:
            abort(400, "orderId is missing")
        return order_id, _web.language_named(request.args.get("lang"), language)

    def details_of(order_id: str) -> Payment | None:
        try:
            return satim.status(order_id)
        except SatimError:
            logger.warning("order %s: no date for the receipt", order_id, exc_info=True)
            return None

    @blueprint.get("/return")
    def result() -> ResponseReturnValue:
        order_id, chosen = asked()
        try:
            payment = satim.confirm(order_id, language=chosen)
        except SatimError as error:
            if _web.is_unknown(error):
                abort(404)
            logger.warning("order %s: SATIM did not answer", order_id, exc_info=True)
            page = _web.waiting_page(chosen)
            return page.html, page.status, _web.NO_STORE
        if _web.is_finished(payment):
            try:
                response = on_result(payment)
            except HTTPException:
                raise
            except Exception:
                # The customer may have paid: this page says not to pay twice, and asks again.
                logger.exception("order %s: on_result failed", order_id)
                page = _web.waiting_page(chosen, status=500)
                return page.html, page.status, _web.NO_STORE
            if response is not None:
                return response
        receipt = None
        if _web.has_receipt(payment):
            receipt = _web.receipt_of(
                payment, details_of(order_id), merchant=merchant, language=chosen
            )
        page = _web.result_page(payment, receipt, language=chosen)
        return page.html, page.status, _web.NO_STORE

    @blueprint.get("/receipt.pdf")
    def receipt() -> ResponseReturnValue:
        order_id, chosen = asked()
        try:
            payment = satim.confirm(order_id, language=chosen)
        except SatimError as error:
            abort(404 if _web.is_unknown(error) else 503)
        if not _web.has_receipt(payment):
            abort(404)
        receipt = _web.receipt_of(payment, details_of(order_id), merchant=merchant, language=chosen)
        response = make_response(receipt.pdf())
        response.headers.update(_web.NO_STORE)
        response.headers["Content-Type"] = "application/pdf"
        response.headers["Content-Disposition"] = f'attachment; filename="{receipt.filename}"'
        return response

    return blueprint
