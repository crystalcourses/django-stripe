from django.contrib import admin

from payments.models import Discount, Item, Order, OrderItem, Tax


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "price", "currency", "is_active", "created_at")
    list_filter = ("currency", "is_active")
    search_fields = ("name", "description")


@admin.register(Discount)
class DiscountAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "percent_off", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(Tax)
class TaxAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "percentage", "inclusive", "is_active")
    list_filter = ("inclusive", "is_active")
    search_fields = ("name",)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    verbose_name = "Товар"
    verbose_name_plural = "Товары в заказе"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "status",
        "discount",
        "tax",
        "stripe_session_id",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("stripe_session_id", "stripe_payment_intent_id")
    inlines = (OrderItemInline,)
