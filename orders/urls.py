from django.urls import path
from . import views

app_name = "orders"

urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),
    path("payment/return/<int:order_id>/", views.payment_return, name="payment_return"),
    path("yookassa/webhook/", views.yookassa_webhook, name="yookassa_webhook"),
    path("success/<int:order_id>/", views.success, name="success"),
    path("history/", views.history, name="history"),
]
