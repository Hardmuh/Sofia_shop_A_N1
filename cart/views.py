from decimal import Decimal

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from catalog.models import Product

from .cart import Cart
from .forms import CartAddProductForm


def format_money(value):
    return f"{Decimal(value):.2f} €"


@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id, is_active=True)
    form = CartAddProductForm(request.POST)

    if form.is_valid():
        quantity = form.cleaned_data["quantity"]
        if product.stock <= 0:
            messages.error(request, "Товара нет в наличии.")
        else:
            cart.add(
                product=product,
                quantity=quantity,
                override_quantity=form.cleaned_data["override"],
            )
            messages.success(request, f"«{product.name}» добавлен в корзину.")

    return redirect(request.POST.get("next") or "cart:detail")


@require_POST
def cart_update(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id, is_active=True)

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    quantity = max(0, min(quantity, product.stock))

    if quantity == 0:
        cart.remove(product)
        return JsonResponse({
            "ok": True,
            "removed": True,
            "quantity": 0,
            "cart_total": format_money(cart.get_total_price()),
            "cart_count": len(cart),
        })

    cart.add(product=product, quantity=quantity, override_quantity=True)
    item = cart.cart.get(str(product.id), {})
    price = Decimal(item.get("price", product.price))

    return JsonResponse({
        "ok": True,
        "removed": False,
        "quantity": quantity,
        "line_total": format_money(price * quantity),
        "cart_total": format_money(cart.get_total_price()),
        "cart_count": len(cart),
    })


@require_POST
def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.remove(product)
    return redirect("cart:detail")


def cart_detail(request):
    cart = Cart(request)
    for item in cart:
        item["update_quantity_form"] = CartAddProductForm(
            initial={"quantity": item["quantity"], "override": True}
        )
    return render(request, "cart/detail.html", {"cart": cart})
