"""Ready-made FastAPI routes: the page where the customer comes back, and the PDF receipt."""

import inspect
import logging
from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import APIRouter, Query, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse
from starlette.exceptions import HTTPException

from satim import _web
from satim._api import Language
from satim.client import AsyncSatimClient
from satim.errors import SatimError
from satim.models import Payment

__all__ = ["OnResult", "satim_router"]

logger = logging.getLogger("satim")

OnResult = Callable[[Payment], Response | None] | Callable[[Payment], Awaitable[Response | None]]
OrderId = Annotated[str, Query(alias="orderId", max_length=64)]
Lang = Annotated[str | None, Query(max_length=10)]


def satim_router(
    satim: AsyncSatimClient, *, on_result: OnResult, merchant: str, language: Language = "fr"
) -> APIRouter:
    """Two routes: `satim_return`, the `return_url` of your orders, and `satim_receipt`.

    `on_result` gets each finished payment: paid, refused or refunded. It can be called several
    times for the same one, so it must deliver only once, and only if the amount is right. It may
    return a response, such as a redirection, that replaces the ready-made page.
    """
    router = APIRouter(include_in_schema=False)

    async def tell(payment: Payment) -> Response | None:
        if inspect.iscoroutinefunction(on_result):
            response = await on_result(payment)
        else:
            response = await run_in_threadpool(on_result, payment)
            if inspect.isawaitable(response):
                response = await response
        return response if isinstance(response, Response) else None

    async def details_of(order_id: str) -> Payment | None:
        try:
            return await satim.status(order_id)
        except SatimError:
            logger.warning("order %s: no date for the receipt", order_id, exc_info=True)
            return None

    @router.get("/return", name="satim_return")
    async def result(order_id: OrderId, lang: Lang = None) -> Response:
        chosen = _web.language_named(lang, language)
        try:
            payment = await satim.confirm(order_id, language=chosen)
        except SatimError as error:
            if _web.is_unknown(error):
                raise HTTPException(404, "Unknown order") from error
            logger.warning("order %s: SATIM did not answer", order_id, exc_info=True)
            page = _web.waiting_page(chosen)
            return HTMLResponse(page.html, page.status, _web.NO_STORE)
        if _web.is_finished(payment):
            try:
                response = await tell(payment)
            except HTTPException:
                raise
            except Exception:
                # The customer may have paid: this page says not to pay twice, and asks again.
                logger.exception("order %s: on_result failed", order_id)
                page = _web.waiting_page(chosen, status=500)
                return HTMLResponse(page.html, page.status, _web.NO_STORE)
            if response is not None:
                return response
        receipt = None
        if _web.has_receipt(payment):
            receipt = _web.receipt_of(
                payment, await details_of(order_id), merchant=merchant, language=chosen
            )
        page = _web.result_page(payment, receipt, language=chosen)
        return HTMLResponse(page.html, page.status, _web.NO_STORE)

    @router.get("/receipt.pdf", name="satim_receipt")
    async def receipt_pdf(order_id: OrderId, lang: Lang = None) -> Response:
        chosen = _web.language_named(lang, language)
        try:
            payment = await satim.confirm(order_id, language=chosen)
        except SatimError as error:
            status = 404 if _web.is_unknown(error) else 503
            raise HTTPException(status, "No receipt for the moment") from error
        if not _web.has_receipt(payment):
            raise HTTPException(404, "This payment has no receipt")
        receipt = _web.receipt_of(
            payment, await details_of(order_id), merchant=merchant, language=chosen
        )
        content = await run_in_threadpool(receipt.pdf)
        disposition = f'attachment; filename="{receipt.filename}"'
        headers = {**_web.NO_STORE, "Content-Disposition": disposition}
        return Response(content, media_type="application/pdf", headers=headers)

    return router
