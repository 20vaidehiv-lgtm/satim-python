import uuid

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache

from satim import SatimError
from satim.django.models import Payment
from shop.forms import TicketForm
from shop.models import Order
from shop.screenings import SCREENINGS
from shop.texts import TEXTS, language


def home(request: HttpRequest) -> HttpResponse:
    return render(request, "shop/home.html", {"screenings": SCREENINGS.values()})


def terms(request: HttpRequest) -> HttpResponse:
    return render(request, "shop/terms.html")


def buy(request: HttpRequest, slug: str) -> HttpResponse:
    screening = SCREENINGS.get(slug)
    if screening is None:
        raise Http404("Unknown screening")
    seats = request.POST.get("seats") or request.GET.get("seats", "1")
    form = TicketForm(request.POST or None, initial={"seats": seats})
    if form.is_valid():
        seats = form.cleaned_data["seats"]
        order = Order.objects.create(
            screening_slug=slug, seats=seats, amount=screening.price * seats
        )
        try:
            payment = Payment.objects.start(
                request=request,
                amount=order.amount,
                reference=str(order.token),
                description=f"{screening.titles[language()]} x {seats}",
                next_url=order.get_absolute_url(),
            )
        except SatimError:
            form.add_error(None, TEXTS[language()]["unavailable"])
        else:
            return redirect(payment.form_url)
    chosen = int(seats) if str(seats) in ("1", "2", "3", "4") else 1
    context = {"screening": screening, "form": form, "total": screening.price * chosen}
    return render(request, "shop/buy.html", context)


@never_cache
def order(request: HttpRequest, token: uuid.UUID) -> HttpResponse:
    order = get_object_or_404(Order, token=token)
    return render(request, "shop/order.html", {"order": order, "payment": order.payment})
