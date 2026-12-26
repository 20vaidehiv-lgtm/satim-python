import os
from collections.abc import Iterable
from wsgiref.types import StartResponse, WSGIEnvironment

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "shop.settings")
shop = get_wsgi_application()

from shop import bank  # noqa: E402 - Django must be ready first


def application(environ: WSGIEnvironment, start_response: StartResponse) -> Iterable[bytes]:
    if environ.get("PATH_INFO") == bank.PAYMENT_PAGE:
        return bank.mounted(environ, start_response)
    return shop(environ, start_response)


bank.reconcile_forever()
