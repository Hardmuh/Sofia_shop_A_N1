from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Product, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    readonly_fields = ("image_preview",)
    fields = ("image_preview", "image", "alt_text", "sort_order")

    @admin.display(description="Превью")
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html('<img src="{}" style="width:86px;height:70px;object-fit:cover;border-radius:8px;" />', obj.image.url)
        return "Фото ещё не загружено"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("image_preview", "name", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)
    readonly_fields = ("image_preview",)

    @admin.display(description="Фото")
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html('<img src="{}" style="width:70px;height:54px;object-fit:cover;border-radius:8px;" />', obj.image.url)
        return "—"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("main_image_preview", "name", "category", "price", "stock", "is_active", "is_featured")
    list_filter = ("category", "is_active", "is_featured")
    list_editable = ("price", "stock", "is_active", "is_featured")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "description")
    readonly_fields = ("main_image_preview",)
    inlines = [ProductImageInline]

    @admin.display(description="Фото")
    def main_image_preview(self, obj):
        if obj and obj.main_image:
            return format_html('<img src="{}" style="width:80px;height:64px;object-fit:cover;border-radius:8px;" />', obj.main_image.url)
        return "Фото ещё не загружено"
