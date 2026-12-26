from django.urls import path

from satim.django import views

app_name = "satim"
urlpatterns = [
    path("<uuid:token>/", views.result, name="result"),
    path("<uuid:token>/receipt.pdf", views.receipt_pdf, name="receipt-pdf"),
    path("<uuid:token>/email/", views.receipt_email, name="receipt-email"),
]
