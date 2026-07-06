# Generated manually for adding payment method to orders.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0002_delivery_method_address_optional"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="payment_method",
            field=models.CharField(
                choices=[
                    ("online", "Онлайн"),
                    ("cash", "Наличными"),
                    ("sbp", "Переводом по СБП"),
                ],
                default="cash",
                max_length=20,
                verbose_name="Способ оплаты",
            ),
        ),
    ]
