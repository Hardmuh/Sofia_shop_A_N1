import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from accounts.models import Profile
from cart.cart import Cart

from .forms import CheckoutForm
from .models import Order, OrderItem
from .payments import (
    PaymentGatewayError,
    create_yookassa_payment,
    is_yookassa_configured,
    process_yookassa_webhook,
    sync_yookassa_order,
)


@login_required
@transaction.atomic
def checkout(request):
    cart = Cart(request)
    recent_order = None
    recent_order_id = request.session.pop("checkout_success_order_id", None)

    if recent_order_id:
        recent_order = (
            request.user.orders
            .prefetch_related("items__product")
            .filter(id=recent_order_id)
            .first()
        )
        if recent_order and recent_order.is_online_payment:
            try:
                sync_yookassa_order(recent_order)
            except PaymentGatewayError:
                pass

    if len(cart) == 0 and recent_order is None:
        messages.info(request, "Корзина пуста.")
        return redirect("catalog:product_list")

    profile, _ = Profile.objects.get_or_create(user=request.user)
    initial = {
        "first_name": request.user.first_name,
        "last_name": request.user.last_name,
        "email": request.user.email,
        "phone": profile.phone,
        "address": profile.address,
        "payment_method": Order.PaymentMethod.CASH,
    }
    form = CheckoutForm(request.POST or None, initial=initial)

    if request.method == "POST" and form.is_valid() and len(cart) > 0:
        order = form.save(commit=False)
        order.user = request.user

        if order.payment_method == Order.PaymentMethod.ONLINE:
            if not is_yookassa_configured():
                form.add_error("payment_method", "ЮKassa не настроена. Добавьте YOOKASSA_SHOP_ID и YOOKASSA_SECRET_KEY.")
                return render(request, "orders/checkout.html", {"form": form, "cart": cart, "recent_order": recent_order})
            order.payment_status = Order.PaymentStatus.WAITING
        else:
            order.payment_status = Order.PaymentStatus.MANUAL

        order.save()

        for item in cart:
            OrderItem.objects.create(
                order=order,
                product=item["product"],
                price=item["price"],
                quantity=item["quantity"],
            )

        if order.payment_method == Order.PaymentMethod.ONLINE:
            try:
                create_yookassa_payment(order, request)
            except PaymentGatewayError as exc:
                order.payment_status = Order.PaymentStatus.CANCELED
                order.status = Order.Status.CANCELED
                order.save(update_fields=["payment_status", "status", "updated_at"])
                messages.error(request, f"Не удалось создать платеж ЮKassa: {exc}")
                return render(request, "orders/checkout.html", {"form": form, "cart": cart, "recent_order": recent_order})

            cart.clear()
            return redirect(order.payment_confirmation_url)

        cart.clear()
        request.session["checkout_success_order_id"] = order.id
        return redirect("orders:checkout")

    return render(
        request,
        "orders/checkout.html",
        {"form": form, "cart": cart, "recent_order": recent_order},
    )


@login_required
def payment_return(request, order_id):
    order = get_object_or_404(request.user.orders.prefetch_related("items__product"), id=order_id)
    if order.is_online_payment:
        try:
            sync_yookassa_order(order)
        except PaymentGatewayError:
            messages.warning(request, "Заказ создан, но статус оплаты пока не удалось проверить. Он обновится автоматически после уведомления ЮKassa.")
    request.session["checkout_success_order_id"] = order.id
    return redirect("orders:checkout")


@csrf_exempt
@require_POST
def yookassa_webhook(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return HttpResponseBadRequest("Invalid JSON")

    process_yookassa_webhook(payload)
    return JsonResponse({"ok": True})


@login_required
def success(request, order_id):
    order = request.user.orders.prefetch_related("items__product").get(id=order_id)
    return render(request, "orders/success.html", {"order": order})


@login_required
def history(request):
    orders = request.user.orders.prefetch_related("items__product")
    return render(request, "orders/history.html", {"orders": orders})
