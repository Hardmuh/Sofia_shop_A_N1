from django import forms

from .models import Order


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = (
            "first_name",
            "last_name",
            "email",
            "phone",
            "delivery_method",
            "address",
            "payment_method",
            "comment",
        )
        widgets = {
            "delivery_method": forms.RadioSelect,
            "payment_method": forms.RadioSelect,
            "comment": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["address"].required = False
        self.fields["address"].widget.attrs.update({
            "placeholder": "Улица, дом, квартира",
            "data-courier-address": "true",
        })
        self.fields["phone"].widget.attrs.update({"placeholder": "+371 ..."})

    def clean(self):
        cleaned_data = super().clean()
        delivery_method = cleaned_data.get("delivery_method")
        address = (cleaned_data.get("address") or "").strip()

        if delivery_method == Order.DeliveryMethod.COURIER and not address:
            self.add_error("address", "Для доставки курьером нужно указать адрес.")

        if delivery_method == Order.DeliveryMethod.PICKUP:
            cleaned_data["address"] = ""

        return cleaned_data
