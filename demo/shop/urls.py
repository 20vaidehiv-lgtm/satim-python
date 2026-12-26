from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from shop import views

urlpatterns = [
    path("", views.home, name="home"),
    path("terms/", views.terms, name="terms"),
    path("buy/<slug:slug>/", views.buy, name="buy"),
    path("orders/<uuid:token>/", views.order, name="order"),
    path("payments/", include("satim.django.urls")),
    path("captcha/", include("captcha.urls")),
    path("i18n/", include("django.conf.urls.i18n")),
    # Everybody shares the demo account: nobody may change its password.
    path("admin/password_change/", RedirectView.as_view(url="/admin/")),
    path("admin/", admin.site.urls),
]
