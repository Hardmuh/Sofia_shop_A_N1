from django.db.models import F
from django.shortcuts import render

from catalog.models import Category, Product


def home(request):
    categories = Category.objects.filter(is_active=True)[:6]
    featured_products = (
        Product.objects.filter(is_active=True, is_featured=True)
        .select_related("category")[:8]
    )
    sale_products = (
        Product.objects.filter(
            is_active=True,
            old_price__isnull=False,
            old_price__gt=F("price"),
        )
        .select_related("category")[:3]
    )
    return render(
        request,
        "core/home.html",
        {
            "categories": categories,
            "featured_products": featured_products,
            "sale_products": sale_products,
        },
    )


def about(request):
    return render(request, "core/about.html")


def promotions(request):
    products = (
        Product.objects.filter(
            is_active=True,
            old_price__isnull=False,
            old_price__gt=F("price"),
        )
        .select_related("category")
        .order_by("-updated_at")
    )
    return render(request, "core/promotions.html", {"products": products})
