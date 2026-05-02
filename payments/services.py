import stripe
from django.conf import settings

from payments.exceptions import (
    OrderValidationError,
    PaymentConfigurationError,
    PaymentCreationError,
)
from payments.models import Currency, Discount, Item, Order, OrderStatus, Tax


class StripeCheckoutService:
    def __init__(self, site_url: str):
        self.site_url = site_url.rstrip("/")

    def create_item_session(self, item: Item) -> str:
        self._configure_stripe(item.currency)

        try:
            session = stripe.checkout.Session.create(
                mode="payment",
                payment_method_types=["card"],
                line_items=[self._build_line_item(item=item, quantity=1)],
                success_url=(
                    f"{self.site_url}/success/"
                    f"?session_id={{CHECKOUT_SESSION_ID}}"
                    f"&type=item"
                    f"&item_id={item.id}"
                ),
                cancel_url=f"{self.site_url}/item/{item.id}/",
                metadata={
                    "type": "item",
                    "item_id": str(item.id),
                },
            )
        except stripe.StripeError as exc:
            raise PaymentCreationError(self._get_stripe_error_message(exc)) from exc

        return session.id

    def create_order_session(self, order: Order) -> str:
        order_items = list(order.order_items.select_related("item"))
        currency = self._get_order_currency(order_items)
        tax_rate_id = self._create_tax_rate(order.tax, currency) if order.tax else None
        coupon_id = (
            self._create_coupon(order.discount, currency) if order.discount else None
        )

        self._configure_stripe(currency)

        line_items = [
            self._build_line_item(
                item=order_item.item,
                quantity=order_item.quantity,
                tax_rate_id=tax_rate_id,
            )
            for order_item in order_items
        ]

        discounts = [{"coupon": coupon_id}] if coupon_id else []

        try:
            session = stripe.checkout.Session.create(
                mode="payment",
                payment_method_types=["card"],
                line_items=line_items,
                discounts=discounts,
                success_url=(
                    f"{self.site_url}/success/"
                    f"?session_id={{CHECKOUT_SESSION_ID}}"
                    f"&type=order"
                    f"&order_id={order.id}"
                ),
                cancel_url=f"{self.site_url}/order/{order.id}/",
                metadata={
                    "type": "order",
                    "order_id": str(order.id),
                },
            )
        except stripe.StripeError as exc:
            raise PaymentCreationError(self._get_stripe_error_message(exc)) from exc

        order.status = OrderStatus.CREATED
        order.stripe_session_id = session.id
        order.save(update_fields=["status", "stripe_session_id", "updated_at"])

        return session.id

    def sync_order_payment_status(self, order: Order, session_id: str) -> Order:
        self._configure_stripe(order.currency)

        try:
            session = stripe.checkout.Session.retrieve(session_id)
        except stripe.StripeError as exc:
            raise PaymentCreationError(self._get_stripe_error_message(exc)) from exc

        order.stripe_session_id = session.id

        if session.payment_intent:
            order.stripe_payment_intent_id = session.payment_intent

        if session.payment_status == "paid":
            order.status = OrderStatus.PAID

        order.save(
            update_fields=[
                "status",
                "stripe_session_id",
                "stripe_payment_intent_id",
                "updated_at",
            ]
        )

        return order

    def _configure_stripe(self, currency: str) -> None:
        stripe.api_key = self._get_secret_key(currency)

    def _get_secret_key(self, currency: str) -> str:
        currency_key_map = {
            Currency.USD: settings.STRIPE_SECRET_KEY_USD,
            Currency.EUR: settings.STRIPE_SECRET_KEY_EUR,
        }

        secret_key = (
            currency_key_map.get(currency) or settings.STRIPE_DEFAULT_SECRET_KEY
        )

        if not secret_key:
            raise PaymentConfigurationError("Секретный ключ Stripe не настроен")

        return secret_key

    def _build_line_item(
        self, item: Item, quantity: int, tax_rate_id: str | None = None
    ) -> dict:
        product_data = {"name": item.name}

        if item.description:
            product_data["description"] = item.description

        line_item = {
            "price_data": {
                "currency": item.currency,
                "unit_amount": item.unit_amount,
                "product_data": product_data,
            },
            "quantity": quantity,
        }

        if tax_rate_id:
            line_item["tax_rates"] = [tax_rate_id]

        return line_item

    def _create_coupon(self, discount: Discount, currency: str) -> str:
        self._configure_stripe(currency)

        try:
            coupon = stripe.Coupon.create(
                name=discount.name,
                percent_off=float(discount.percent_off),
                duration="once",
            )
        except stripe.StripeError as exc:
            raise PaymentCreationError(self._get_stripe_error_message(exc)) from exc

        return coupon.id

    def _create_tax_rate(self, tax: Tax, currency: str) -> str:
        self._configure_stripe(currency)

        try:
            tax_rate = stripe.TaxRate.create(
                display_name=tax.name,
                percentage=float(tax.percentage),
                inclusive=tax.inclusive,
            )
        except stripe.StripeError as exc:
            raise PaymentCreationError(self._get_stripe_error_message(exc)) from exc

        return tax_rate.id

    def _get_order_currency(self, order_items: list) -> str:
        if not order_items:
            raise OrderValidationError("В заказе должен быть хотя бы один товар")

        currencies = {order_item.item.currency for order_item in order_items}

        if len(currencies) > 1:
            raise OrderValidationError("Все товары в заказе должны быть в одной валюте")

        inactive_items = [
            order_item.item.name
            for order_item in order_items
            if not order_item.item.is_active
        ]

        if inactive_items:
            raise OrderValidationError(
                f"В заказе есть неактивные товары: {', '.join(inactive_items)}"
            )

        return order_items[0].item.currency

    def _get_stripe_error_message(self, exc: stripe.StripeError) -> str:
        return getattr(exc, "user_message", None) or str(exc)
