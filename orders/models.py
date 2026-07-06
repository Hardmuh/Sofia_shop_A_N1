from django.conf import settings
from django.db import models
from django.utils import timezone

from catalog.models import Product


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новый"
        PROCESSING = "processing", "В обработке"
        READY = "ready", "Готов"
        COMPLETED = "completed", "Завершён"
        CANCELED = "canceled", "Отменён"

    class DeliveryMethod(models.TextChoices):
        PICKUP = "pickup", "Самовывоз"
        COURIER = "courier", "Курьером"

    class PaymentMethod(models.TextChoices):
        ONLINE = "online", "Онлайн через ЮKassa"
        CASH = "cash", "Наличными"
        SBP = "sbp", "Переводом по СБП"

    class PaymentStatus(models.TextChoices):
        WAITING = "waiting", "Ожидает оплаты"
        PAID = "paid", "Оплачен"
        CANCELED = "canceled", "Оплата отменена"
        MANUAL = "manual", "Ручная оплата"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="orders",
        null=True,
        verbose_name="Пользователь",
    )
    first_name = models.CharField("Имя", max_length=100)
    last_name = models.CharField("Фамилия", max_length=100)
    email = models.EmailField("Email")
    phone = models.CharField("Телефон", max_length=30)
    delivery_method = models.CharField(
        "Способ доставки",
        max_length=20,
        choices=DeliveryMethod.choices,
        default=DeliveryMethod.PICKUP,
    )
    address = models.CharField("Адрес", max_length=255, blank=True)
    payment_method = models.CharField(
        "Способ оплаты",
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH,
    )
    payment_status = models.CharField(
        "Статус оплаты",
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.MANUAL,
    )
    yookassa_payment_id = models.CharField("ID платежа ЮKassa", max_length=120, blank=True)
    payment_confirmation_url = models.URLField("Ссылка на оплату", blank=True)
    paid_at = models.DateTimeField("Оплачен", null=True, blank=True)
    payment_canceled_at = models.DateTimeField("Оплата отменена", null=True, blank=True)
    comment = models.TextField("Комментарий", blank=True)
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Изменён", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"

    def __str__(self):
        return f"Заказ №{self.pk}"

    def get_total_price(self):
        return sum(item.get_cost() for item in self.items.all())

    @property
    def is_online_payment(self):
        return self.payment_method == self.PaymentMethod.ONLINE

    @property
    def can_pay_online(self):
        return (
            self.is_online_payment
            and self.payment_status == self.PaymentStatus.WAITING
            and bool(self.payment_confirmation_url)
        )

    def mark_manual_payment(self):
        if self.payment_method != self.PaymentMethod.ONLINE:
            self.payment_status = self.PaymentStatus.MANUAL

    def mark_paid(self):
        self.payment_status = self.PaymentStatus.PAID
        self.paid_at = timezone.now()


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Заказ",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="order_items",
        verbose_name="Товар",
    )
    price = models.DecimalField("Цена", max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField("Количество", default=1)

    class Meta:
        verbose_name = "Позиция заказа"
        verbose_name_plural = "Позиции заказа"

    def __str__(self):
        return f"{self.product} × {self.quantity}"

    def get_cost(self):
        return self.price * self.quantity
