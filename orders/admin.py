from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "price", "quantity")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "delivery_method", "payment_method", "payment_status", "status", "created_at")
    list_filter = ("status", "delivery_method", "payment_method", "payment_status", "created_at")
    search_fields = ("id", "first_name", "last_name", "email", "phone", "address", "yookassa_payment_id")
    inlines = [OrderItemInline]
