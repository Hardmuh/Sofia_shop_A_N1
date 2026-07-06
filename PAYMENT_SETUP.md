# Подключение ЮKassa

В проект добавлена онлайн-оплата через ЮKassa для способа оплаты **Онлайн через ЮKassa**.

## 1. Переменные окружения

В PyCharm открой:

`Run -> Edit Configurations -> Environment variables`

Добавь:

```env
YOOKASSA_SHOP_ID=твой_shop_id
YOOKASSA_SECRET_KEY=твой_secret_key
YOOKASSA_CURRENCY=RUB
YOOKASSA_PAYMENT_TTL_MINUTES=30
SITE_BASE_URL=https://твоя-ngrok-ссылка.ngrok-free.app
```

Если у тебя уже есть `PYTHONUNBUFFERED=1`, добавь всё в одну строку через `;`:

```env
PYTHONUNBUFFERED=1;YOOKASSA_SHOP_ID=твой_shop_id;YOOKASSA_SECRET_KEY=твой_secret_key;YOOKASSA_CURRENCY=RUB;YOOKASSA_PAYMENT_TTL_MINUTES=30;SITE_BASE_URL=https://твоя-ngrok-ссылка.ngrok-free.app
```

## 2. Миграции

После замены проекта обязательно выполни:

```bash
python manage.py migrate
```

## 3. Локальный webhook через ngrok

Запусти Django:

```bash
python manage.py runserver
```

Во втором терминале запусти ngrok:

```bash
ngrok http 8000
```

В `SITE_BASE_URL` укажи HTTPS-ссылку ngrok без слеша в конце.

Webhook URL для ЮKassa:

```text
https://твоя-ngrok-ссылка.ngrok-free.app/orders/yookassa/webhook/
```

В личном кабинете ЮKassa включи события:

```text
payment.succeeded
payment.canceled
```

## 4. Как работает

1. Покупатель выбирает оплату **Онлайн через ЮKassa**.
2. После подтверждения заказа проект создает платеж в ЮKassa.
3. Покупателя перекидывает на страницу оплаты.
4. После оплаты ЮKassa возвращает пользователя обратно в магазин.
5. Webhook обновляет статус оплаты заказа.

## 5. Проверка ожидающих платежей вручную

Можно вручную обновить статусы ожидающих платежей:

```bash
python manage.py sync_yookassa_payments
```
