from decimal import Decimal, InvalidOperation

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Category, Product


def parse_price(value):
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value).replace(",", "."))
    except (InvalidOperation, ValueError):
        return None


def product_list(request, slug=None):
    category = None
    categories = Category.objects.filter(is_active=True)
    products = Product.objects.filter(
        is_active=True,
        category__is_active=True,
    ).select_related("category")

    if slug:
        category = get_object_or_404(categories, slug=slug)
        products = products.filter(category=category)

    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    min_price_raw = request.GET.get("min_price", "").strip()
    max_price_raw = request.GET.get("max_price", "").strip()
    min_price = parse_price(min_price_raw)
    max_price = parse_price(max_price_raw)
    if min_price is not None:
        products = products.filter(price__gte=min_price)
    if max_price is not None:
        products = products.filter(price__lte=max_price)

    sort = request.GET.get("sort", "new")
    sort_map = {
        "price_asc": "price",
        "price_desc": "-price",
        "name": "name",
        "new": "-created_at",
    }
    products = products.order_by(sort_map.get(sort, "-created_at"))

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    pagination_params = request.GET.copy()
    pagination_params.pop("page", None)

    return render(
        request,
        "catalog/product_list.html",
        {
            "category": category,
            "categories": categories,
            "page_obj": page_obj,
            "query": query,
            "sort": sort,
            "min_price": min_price_raw,
            "max_price": max_price_raw,
            "pagination_query": pagination_params.urlencode(),
        },
    )


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category").prefetch_related("images"),
        slug=slug,
        is_active=True,
    )
    related_products = (
        Product.objects.filter(
            category=product.category,
            is_active=True,
        )
        .exclude(pk=product.pk)
        .select_related("category")[:4]
    )
    return render(
        request,
        "catalog/product_detail.html",
        {"product": product, "related_products": related_products},
    )
