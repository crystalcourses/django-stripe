from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Currency(models.TextChoices):
    USD = "usd", "USD"
    EUR = "eur", "EUR"


class Item(models.Model):
    name = models.CharField("Название", max_length=255)
    description = models.TextField("Описание", blank=True)
    price = models.DecimalField(
        "Цена",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.50"))],
    )
    currency = models.CharField(
        "Валюта",
        max_length=3,
        choices=Currency.choices,
        default=Currency.USD,
    )
    is_active = models.BooleanField("Активен", default=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    updated_at = models.DateTimeField("Дата обновления", auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Товар"
        verbose_name_plural = "Товары"

    @property
    def unit_amount(self):
        return int((self.price * Decimal("100")).quantize(Decimal("1")))

    def __str__(self):
        return f"{self.name} ({self.price} {self.currency.upper()})"


class Discount(models.Model):
    name = models.CharField("Название", max_length=255)
    percent_off = models.DecimalField(
        "Процент скидки",
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01")),
            MaxValueValidator(Decimal("100.00")),
        ],
    )
    is_active = models.BooleanField("Активна", default=True)

    class Meta:
        verbose_name = "Скидка"
        verbose_name_plural = "Скидки"

    def __str__(self):
        return f"{self.name} ({self.percent_off}%)"


class Tax(models.Model):
    name = models.CharField("Название", max_length=255)
    percentage = models.DecimalField(
        "Процент налога",
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01")),
            MaxValueValidator(Decimal("100.00")),
        ],
    )
    inclusive = models.BooleanField("Включён в стоимость", default=False)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Налог"
        verbose_name_plural = "Налоги"

    def __str__(self):
        return f"{self.name} ({self.percentage}%)"


class OrderStatus(models.TextChoices):
    DRAFT = "draft", "Черновик"
    CREATED = "created", "Создан"
    PAID = "paid", "Оплачен"
    CANCELED = "canceled", "Отменён"


class Order(models.Model):
    items = models.ManyToManyField(
        Item,
        through="OrderItem",
        related_name="orders",
        verbose_name="Товары",
    )
    discount = models.ForeignKey(
        Discount,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="Скидка",
    )
    tax = models.ForeignKey(
        Tax,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="Налог",
    )
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.DRAFT,
    )
    stripe_session_id = models.CharField(
        "Stripe Session ID", max_length=255, blank=True
    )
    stripe_payment_intent_id = models.CharField(
        "Stripe Payment Intent ID", max_length=255, blank=True
    )
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    updated_at = models.DateTimeField("Дата обновления", auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"

    @property
    def subtotal(self):
        return sum(order_item.total for order_item in self.order_items.all())

    @property
    def currency(self):
        first_item = self.order_items.select_related("item").first()
        return first_item.item.currency if first_item else Currency.USD

    def __str__(self):
        return f"Заказ #{self.pk or 'новый'}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="order_items",
        verbose_name="Заказ",
    )
    item = models.ForeignKey(
        Item,
        on_delete=models.PROTECT,
        related_name="order_items",
        verbose_name="Товар",
    )
    quantity = models.PositiveIntegerField("Количество", default=1)

    class Meta:
        verbose_name = "Товар в заказе"
        verbose_name_plural = "Товары в заказе"

    @property
    def total(self):
        return self.item.price * self.quantity

    def __str__(self):
        return f"{self.item.name} x {self.quantity}"
