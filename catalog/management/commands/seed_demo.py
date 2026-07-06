from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from accounts.models import Profile
from catalog.models import Category, Product, ProductImage
from orders.models import Order, OrderItem

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:  # pragma: no cover
    Image = None


class Command(BaseCommand):
    help = "Заполняет базу тестовыми категориями, товарами, пользователями и заказами."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Удалить старые тестовые данные перед заполнением.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["clear"]:
            Order.objects.filter(email__endswith="@demo.local").delete()
            Product.objects.filter(slug__startswith="demo-").delete()
            Category.objects.filter(slug__startswith="demo-").delete()
            get_user_model().objects.filter(username__startswith="demo_user_").delete()

        categories = self.create_categories()
        products = self.create_products(categories)
        users = self.create_users()
        self.create_orders(users, products)

        self.stdout.write(self.style.SUCCESS("Готово: тестовые данные добавлены."))
        self.stdout.write("Создано/обновлено: 10 категорий, 10 товаров, 10 пользователей, 10 заказов.")

    def make_image(self, title, color):
        if Image is None:
            svg = f"""
            <svg xmlns='http://www.w3.org/2000/svg' width='900' height='700'>
              <rect width='900' height='700' fill='{color}'/>
              <text x='50%' y='50%' text-anchor='middle' fill='#ffffff' font-size='54' font-family='Arial'>{title}</text>
            </svg>
            """.strip()
            return ContentFile(svg.encode("utf-8"), name=f"{slugify(title)}.svg")

        image = Image.new("RGB", (900, 700), color)
        draw = ImageDraw.Draw(image)
        text = title[:24]
        bbox = draw.textbbox((0, 0), text)
        x = (900 - (bbox[2] - bbox[0])) // 2
        y = (700 - (bbox[3] - bbox[1])) // 2
        draw.rounded_rectangle((90, 90, 810, 610), radius=36, outline=(255, 255, 255), width=6)
        draw.text((x, y), text, fill=(255, 255, 255))
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return ContentFile(buffer.getvalue(), name=f"{slugify(title)}.png")

    def create_categories(self):
        names = [
            "Овощи", "Фрукты", "Молочные продукты", "Хлеб", "Мясо",
            "Рыба", "Напитки", "Бакалея", "Сладости", "Заморозка",
        ]
        colors = [
            "#7d9b63", "#d98b5f", "#9ab8c4", "#c49a5d", "#b55f5f",
            "#5f8fb5", "#8f7ac4", "#b9a36b", "#c47799", "#7aa7a3",
        ]
        categories = []
        for index, name in enumerate(names, start=1):
            category, created = Category.objects.get_or_create(
                slug=f"demo-{slugify(name)}",
                defaults={
                    "name": name,
                    "sort_order": index,
                    "is_active": True,
                },
            )
            if created or not category.image:
                category.image.save(f"category-{index}.png", self.make_image(name, colors[index - 1]), save=True)
            categories.append(category)
        return categories

    def create_products(self, categories):
        names = [
            "Томаты сливовидные", "Яблоки сезонные", "Молоко фермерское", "Багет пшеничный",
            "Куриное филе", "Форель охлаждённая", "Сок яблочный", "Рис длиннозёрный",
            "Шоколад молочный", "Ягоды замороженные",
        ]
        products = []
        for index, name in enumerate(names, start=1):
            price = Decimal("59.90") + Decimal(index * 18)
            product, created = Product.objects.get_or_create(
                slug=f"demo-product-{index}",
                defaults={
                    "category": categories[index - 1],
                    "name": name,
                    "description": "Тестовый товар для демонстрации каталога, корзины и оформления заказа.",
                    "price": price,
                    "old_price": price + Decimal("25.00") if index % 3 == 0 else None,
                    "unit": "шт.",
                    "stock": 8 + index,
                    "is_active": True,
                    "is_featured": index % 2 == 0,
                },
            )
            if created or not product.main_image:
                product.main_image.save(
                    f"product-{index}.png",
                    self.make_image(name, "#6d7d67" if index % 2 else "#bd6c4f"),
                    save=True,
                )
            ProductImage.objects.get_or_create(
                product=product,
                sort_order=1,
                defaults={
                    "alt_text": f"Дополнительное фото {name}",
                    "image": product.main_image,
                },
            )
            products.append(product)
        return products

    def create_users(self):
        User = get_user_model()
        users = []
        for index in range(1, 11):
            user, created = User.objects.get_or_create(
                username=f"demo_user_{index}",
                defaults={
                    "first_name": f"Покупатель {index}",
                    "last_name": "Тестовый",
                    "email": f"demo_user_{index}@demo.local",
                },
            )
            if created:
                user.set_password("demo12345")
                user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.phone = f"+37120000{index:03d}"
            profile.address = f"Демо-улица, дом {index}"
            profile.save()
            users.append(user)
        return users

    def create_orders(self, users, products):
        statuses = [choice[0] for choice in Order.Status.choices]
        deliveries = [Order.DeliveryMethod.COURIER, Order.DeliveryMethod.PICKUP]
        for index in range(1, 11):
            user = users[index - 1]
            if Order.objects.filter(email=user.email, comment__icontains="тестовый заказ").exists():
                continue
            delivery_method = deliveries[index % 2]
            order = Order.objects.create(
                user=user,
                first_name=user.first_name,
                last_name=user.last_name,
                email=user.email,
                phone=user.profile.phone,
                address=user.profile.address if delivery_method == Order.DeliveryMethod.COURIER else "",
                delivery_method=delivery_method,
                comment=f"Автоматически созданный тестовый заказ №{index}",
                status=statuses[index % len(statuses)],
            )
            for shift in range(2):
                product = products[(index + shift) % len(products)]
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    price=product.price,
                    quantity=shift + 1,
                )
