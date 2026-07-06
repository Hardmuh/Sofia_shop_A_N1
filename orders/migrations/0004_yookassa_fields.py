from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0003_order_payment_method"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="payment_status",
            field=models.CharField(
                choices=[
                    ("waiting", "Ожидает оплаты"),
                    ("paid", "Оплачен"),
                    ("canceled", "Оплата отменена"),
                    ("manual", "Ручная оплата"),
                ],
                default="manual",
                max_length=20,
                verbose_name="Статус оплаты",
            ),
        ),
        migrations.AddField(
            model_name="order",
            name="yookassa_payment_id",
            field=models.CharField(blank=True, max_length=120, verbose_name="ID платежа ЮKassa"),
        ),
        migrations.AddField(
            model_name="order",
            name="payment_confirmation_url",
            field=models.URLField(blank=True, verbose_name="Ссылка на оплату"),
        ),
        migrations.AddField(
            model_name="order",
            name="paid_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="Оплачен"),
        ),
        migrations.AddField(
            model_name="order",
            name="payment_canceled_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="Оплата отменена"),
        ),
        migrations.AlterField(
            model_name="order",
            name="payment_method",
            field=models.CharField(
                choices=[
                    ("online", "Онлайн через ЮKassa"),
                    ("cash", "Наличными"),
                    ("sbp", "Переводом по СБП"),
                ],
                default="cash",
                max_length=20,
                verbose_name="Способ оплаты",
            ),
        ),
    ]
