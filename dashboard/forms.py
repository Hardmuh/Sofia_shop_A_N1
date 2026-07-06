from django import forms
from django.forms import inlineformset_factory

from catalog.models import Category, Product, ProductImage
from orders.models import Order


class BootstrapModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-check-input"
            else:
                field.widget.attrs["class"] = "form-control"


class CategoryForm(BootstrapModelForm):
    class Meta:
        model = Category
        fields = ("name", "slug", "image", "is_active", "sort_order")


class ProductForm(BootstrapModelForm):
    class Meta:
        model = Product
        fields = (
            "category",
            "name",
            "slug",
            "description",
            "price",
            "old_price",
            "main_image",
            "unit",
            "stock",
            "is_active",
            "is_featured",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
        }


class ProductImageForm(BootstrapModelForm):
    class Meta:
        model = ProductImage
        fields = ("image", "alt_text", "sort_order")


ProductImageFormSet = inlineformset_factory(
    Product,
    ProductImage,
    form=ProductImageForm,
    extra=3,
    can_delete=True,
)


class OrderStatusForm(BootstrapModelForm):
    class Meta:
        model = Order
        fields = ("status",)
