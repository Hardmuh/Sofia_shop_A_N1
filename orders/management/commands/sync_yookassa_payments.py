from django.core.management.base import BaseCommand

from orders.models import Order
from orders.payments import PaymentGatewayError, sync_yookassa_order


class Command(BaseCommand):
    help = "Проверяет ожидающие онлайн-платежи ЮKassa и обновляет статусы заказов."

    def handle(self, *args, **options):
        orders = Order.objects.filter(
            payment_method=Order.PaymentMethod.ONLINE,
            payment_status=Order.PaymentStatus.WAITING,
            yookassa_payment_id__gt="",
        )
        updated = 0
        for order in orders:
            try:
                sync_yookassa_order(order)
                updated += 1
            except PaymentGatewayError as exc:
                self.stderr.write(f"Заказ №{order.id}: {exc}")
        self.stdout.write(self.style.SUCCESS(f"Проверено заказов: {updated}"))
