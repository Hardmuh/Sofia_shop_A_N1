from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date

from accounts.models import Profile
from catalog.models import Category, Product
from orders.models import Order

from .forms import (
    CategoryForm,
    OrderStatusForm,
    ProductForm,
    ProductImageFormSet,
)


@staff_member_required
def index(request):
    context = {
        "product_count": Product.objects.count(),
        "category_count": Category.objects.count(),
        "order_count": Order.objects.count(),
        "user_count": Profile.objects.count(),
        "latest_orders": Order.objects.select_related("user")[:8],
    }
    return render(request, "dashboard/index.html", context)


@staff_member_required
def product_list(request):
    products = Product.objects.select_related("category")

    q = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    status = request.GET.get("status", "").strip()
    stock = request.GET.get("stock", "").strip()
    featured = request.GET.get("featured", "").strip()
    sort = request.GET.get("sort", "newest").strip()

    if q:
        products = products.filter(
            Q(name__icontains=q)
            | Q(slug__icontains=q)
            | Q(description__icontains=q)
            | Q(category__name__icontains=q)
        )

    if category_id.isdigit():
        products = products.filter(category_id=category_id)

    if status == "active":
        products = products.filter(is_active=True)
    elif status == "inactive":
        products = products.filter(is_active=False)

    if stock == "in_stock":
        products = products.filter(stock__gt=0)
    elif stock == "out_of_stock":
        products = products.filter(stock=0)
    elif stock == "low_stock":
        products = products.filter(stock__gt=0, stock__lte=5)

    if featured == "yes":
        products = products.filter(is_featured=True)
    elif featured == "no":
        products = products.filter(is_featured=False)

    sort_map = {
        "newest": "-created_at",
        "oldest": "created_at",
        "name": "name",
        "price_asc": "price",
        "price_desc": "-price",
        "stock_asc": "stock",
        "stock_desc": "-stock",
    }
    products = products.order_by(sort_map.get(sort, "-created_at"))

    context = {
        "products": products,
        "categories": Category.objects.all(),
        "filters": {
            "q": q,
            "category": category_id,
            "status": status,
            "stock": stock,
            "featured": featured,
            "sort": sort,
        },
    }
    return render(request, "dashboard/product_list.html", context)


@staff_member_required
@transaction.atomic
def product_create(request):
    product = Product()
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    formset = ProductImageFormSet(
        request.POST or None,
        request.FILES or None,
        instance=product,
    )

    if request.method == "POST" and form.is_valid() and formset.is_valid():
        product = form.save()
        formset.instance = product
        formset.save()
        messages.success(request, "Товар создан.")
        return redirect("dashboard:product_list")

    return render(
        request,
        "dashboard/product_form.html",
        {"form": form, "formset": formset, "title": "Новый товар"},
    )


@staff_member_required
@transaction.atomic
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    formset = ProductImageFormSet(
        request.POST or None,
        request.FILES or None,
        instance=product,
    )

    if request.method == "POST" and form.is_valid() and formset.is_valid():
        form.save()
        formset.save()
        messages.success(request, "Товар обновлён.")
        return redirect("dashboard:product_list")

    return render(
        request,
        "dashboard/product_form.html",
        {"form": form, "formset": formset, "title": "Редактирование товара"},
    )


@staff_member_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        product.delete()
        messages.success(request, "Товар удалён.")
        return redirect("dashboard:product_list")
    return render(
        request,
        "dashboard/confirm_delete.html",
        {"object": product, "back_url": "dashboard:product_list"},
    )


@staff_member_required
def category_list(request):
    categories = Category.objects.all()

    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    sort = request.GET.get("sort", "default").strip()

    if q:
        categories = categories.filter(Q(name__icontains=q) | Q(slug__icontains=q))

    if status == "active":
        categories = categories.filter(is_active=True)
    elif status == "inactive":
        categories = categories.filter(is_active=False)

    sort_map = {
        "default": "sort_order",
        "name": "name",
        "name_desc": "-name",
        "active_first": "-is_active",
        "inactive_first": "is_active",
    }
    categories = categories.order_by(sort_map.get(sort, "sort_order"), "name")

    return render(
        request,
        "dashboard/category_list.html",
        {
            "categories": categories,
            "filters": {"q": q, "status": status, "sort": sort},
        },
    )


@staff_member_required
def category_create(request):
    form = CategoryForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Категория создана.")
        return redirect("dashboard:category_list")
    return render(
        request,
        "dashboard/simple_form.html",
        {"form": form, "title": "Новая категория"},
    )


@staff_member_required
def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, request.FILES or None, instance=category)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Категория обновлена.")
        return redirect("dashboard:category_list")
    return render(
        request,
        "dashboard/simple_form.html",
        {"form": form, "title": "Редактирование категории"},
    )


@staff_member_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        category.delete()
        messages.success(request, "Категория удалена.")
        return redirect("dashboard:category_list")
    return render(
        request,
        "dashboard/confirm_delete.html",
        {"object": category, "back_url": "dashboard:category_list"},
    )


@staff_member_required
def order_list(request):
    orders = Order.objects.select_related("user")

    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    delivery = request.GET.get("delivery", "").strip()
    payment = request.GET.get("payment", "").strip()
    payment_status = request.GET.get("payment_status", "").strip()
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    sort = request.GET.get("sort", "newest").strip()

    if q:
        order_query = (
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
            | Q(address__icontains=q)
            | Q(user__username__icontains=q)
            | Q(yookassa_payment_id__icontains=q)
        )
        if q.isdigit():
            order_query |= Q(id=int(q))
        orders = orders.filter(order_query)

    if status in dict(Order.Status.choices):
        orders = orders.filter(status=status)

    if delivery in dict(Order.DeliveryMethod.choices):
        orders = orders.filter(delivery_method=delivery)

    if payment in dict(Order.PaymentMethod.choices):
        orders = orders.filter(payment_method=payment)

    if payment_status in dict(Order.PaymentStatus.choices):
        orders = orders.filter(payment_status=payment_status)

    parsed_date_from = parse_date(date_from) if date_from else None
    parsed_date_to = parse_date(date_to) if date_to else None

    if parsed_date_from:
        orders = orders.filter(created_at__date__gte=parsed_date_from)
    if parsed_date_to:
        orders = orders.filter(created_at__date__lte=parsed_date_to)

    sort_map = {
        "newest": "-created_at",
        "oldest": "created_at",
        "status": "status",
        "customer": "last_name",
    }
    orders = orders.order_by(sort_map.get(sort, "-created_at"))

    context = {
        "orders": orders,
        "status_choices": Order.Status.choices,
        "delivery_choices": Order.DeliveryMethod.choices,
        "payment_choices": Order.PaymentMethod.choices,
        "payment_status_choices": Order.PaymentStatus.choices,
        "filters": {
            "q": q,
            "status": status,
            "delivery": delivery,
            "payment": payment,
            "payment_status": payment_status,
            "date_from": date_from,
            "date_to": date_to,
            "sort": sort,
        },
    }
    return render(request, "dashboard/order_list.html", context)


@staff_member_required
def order_update(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related("items__product"), pk=pk)
    form = OrderStatusForm(request.POST or None, instance=order)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Статус заказа обновлён.")
        return redirect("dashboard:order_list")
    return render(
        request,
        "dashboard/order_form.html",
        {"order": order, "form": form},
    )
