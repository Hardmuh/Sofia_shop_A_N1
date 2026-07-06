import base64
import json
import uuid
from decimal import Decimal, ROUND_HALF_UP
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from .models import Order

YOOKASSA_API_URL = "https://api.yookassa.ru/v3"


class PaymentGatewayError(Exception):
    """Ошибка при обращении к платежному шлюзу."""


def is_yookassa_configured():
    return bool(getattr(settings, "YOOKASSA_SHOP_ID", "") and getattr(settings, "YOOKASSA_SECRET_KEY", ""))


def _amount(value):
    return str(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _absolute_url(request, path):
    base_url = getattr(settings, "SITE_BASE_URL", "").strip().rstrip("/")
    if base_url:
        return urljoin(base_url + "/", path.lstrip("/"))
    return request.build_absolute_uri(path)


def _auth_header():
    auth_pair = f"{settings.YOOKASSA_SHOP_ID}:{settings.YOOKASSA_SECRET_KEY}".encode("utf-8")
    token = base64.b64encode(auth_pair).decode("ascii")
    return f"Basic {token}"


def _request(method, endpoint, payload=None, idempotence_key=None):
    if not is_yookassa_configured():
        raise PaymentGatewayError("ЮKassa не настроена: нет YOOKASSA_SHOP_ID или YOOKASSA_SECRET_KEY.")

    data = None
    headers = {
        "Authorization": _auth_header(),
        "Content-Type": "application/json",
    }
    if idempotence_key:
        headers["Idempotence-Key"] = idempotence_key
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    request = Request(f"{YOOKASSA_API_URL}{endpoint}", data=data, headers=headers, method=method)
    try:
        with urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise PaymentGatewayError(f"ЮKassa вернула ошибку {exc.code}: {body}") from exc
    except URLError as exc:
        raise PaymentGatewayError(f"Не получилось подключиться к ЮKassa: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise PaymentGatewayError("ЮKassa вернула некорректный ответ.") from exc


def create_yookassa_payment(order, request):
    return_path = reverse("orders:payment_return", args=[order.id])
    return_url = _absolute_url(request, return_path)

    payload = {
        "amount": {
            "value": _amount(order.get_total_price()),
            "currency": getattr(settings, "YOOKASSA_CURRENCY", "RUB"),
        },
        "capture": True,
        "confirmation": {
            "type": "redirect",
            "return_url": return_url,
        },
        "description": f"Заказ №{order.id} в магазине София",
        "metadata": {
            "order_id": str(order.id),
            "user_id": str(order.user_id or ""),
        },
    }

    payment = _request("POST", "/payments", payload, idempotence_key=str(uuid.uuid4()))
    confirmation_url = payment.get("confirmation", {}).get("confirmation_url", "")

    order.yookassa_payment_id = payment.get("id", "")
    order.payment_confirmation_url = confirmation_url
    order.payment_status = Order.PaymentStatus.WAITING
    order.save(update_fields=["yookassa_payment_id", "payment_confirmation_url", "payment_status", "updated_at"])
    return payment


def get_yookassa_payment(payment_id):
    if not payment_id:
        raise PaymentGatewayError("У заказа нет ID платежа ЮKassa.")
    return _request("GET", f"/payments/{payment_id}")


def apply_yookassa_payment(order, payment):
    status = payment.get("status", "")
    paid = bool(payment.get("paid"))

    changed_fields = ["updated_at"]

    if payment.get("id") and order.yookassa_payment_id != payment.get("id"):
        order.yookassa_payment_id = payment.get("id")
        changed_fields.append("yookassa_payment_id")

    confirmation_url = payment.get("confirmation", {}).get("confirmation_url", "")
    if confirmation_url and order.payment_confirmation_url != confirmation_url:
        order.payment_confirmation_url = confirmation_url
        changed_fields.append("payment_confirmation_url")

    if status == "succeeded" or paid:
        if order.payment_status != Order.PaymentStatus.PAID:
            order.payment_status = Order.PaymentStatus.PAID
            order.paid_at = timezone.now()
            changed_fields.extend(["payment_status", "paid_at"])
        if order.status == Order.Status.NEW:
            order.status = Order.Status.PROCESSING
            changed_fields.append("status")
    elif status == "canceled":
        if order.payment_status != Order.PaymentStatus.CANCELED:
            order.payment_status = Order.PaymentStatus.CANCELED
            order.payment_canceled_at = timezone.now()
            changed_fields.extend(["payment_status", "payment_canceled_at"])
        if order.status == Order.Status.NEW:
            order.status = Order.Status.CANCELED
            changed_fields.append("status")
    elif status in {"pending", "waiting_for_capture"}:
        if order.payment_status != Order.PaymentStatus.WAITING:
            order.payment_status = Order.PaymentStatus.WAITING
            changed_fields.append("payment_status")

    order.save(update_fields=list(dict.fromkeys(changed_fields)))
    return order


def sync_yookassa_order(order):
    if not order.yookassa_payment_id:
        return order
    payment = get_yookassa_payment(order.yookassa_payment_id)
    return apply_yookassa_payment(order, payment)


def process_yookassa_webhook(payload):
    payment_object = payload.get("object", {}) if isinstance(payload, dict) else {}
    payment_id = payment_object.get("id", "")
    order_id = payment_object.get("metadata", {}).get("order_id")

    order = None
    if order_id and str(order_id).isdigit():
        order = Order.objects.filter(id=int(order_id)).first()
    if order is None and payment_id:
        order = Order.objects.filter(yookassa_payment_id=payment_id).first()
    if order is None:
        return None

    if payment_id and is_yookassa_configured():
        try:
            payment_object = get_yookassa_payment(payment_id)
        except PaymentGatewayError:
            pass

    return apply_yookassa_payment(order, payment_object)
