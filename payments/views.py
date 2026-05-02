from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

from payments.exceptions import PaymentError
from payments.models import Item, Order
from payments.services import StripeCheckoutService


def get_checkout_service() -> StripeCheckoutService:
    return StripeCheckoutService(site_url=settings.SITE_URL)


@require_GET
def index(request):
    items = Item.objects.filter(is_active=True).order_by("-created_at")
    orders = (
        Order.objects.select_related("discount", "tax")
        .prefetch_related("order_items__item")
        .order_by("-created_at")[:10]
    )

    return render(
        request,
        "payments/index.html",
        {
            "items": items,
            "orders": orders,
        },
    )


@require_GET
def item_detail(request, item_id: int):
    item = get_object_or_404(Item, id=item_id, is_active=True)

    return render(
        request,
        "payments/item_detail.html",
        {
            "item": item,
            "stripe_public_key": settings.STRIPE_PUBLIC_KEY,
        },
    )


@require_GET
def buy_item(request, item_id: int):
    item = get_object_or_404(Item, id=item_id, is_active=True)

    try:
        session_id = get_checkout_service().create_item_session(item)
    except PaymentError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    return JsonResponse({"id": session_id})


@require_GET
def order_detail(request, order_id: int):
    order = get_object_or_404(
        Order.objects.select_related("discount", "tax").prefetch_related(
            "order_items__item"
        ),
        id=order_id,
    )

    return render(
        request,
        "payments/order_detail.html",
        {
            "order": order,
            "stripe_public_key": settings.STRIPE_PUBLIC_KEY,
        },
    )


@require_GET
def buy_order(request, order_id: int):
    order = get_object_or_404(
        Order.objects.select_related("discount", "tax").prefetch_related(
            "order_items__item"
        ),
        id=order_id,
    )

    try:
        session_id = get_checkout_service().create_order_session(order)
    except PaymentError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    return JsonResponse({"id": session_id})


@require_GET
def success_page(request):
    session_id = request.GET.get("session_id")
    payment_type = request.GET.get("type")
    order_id = request.GET.get("order_id")
    order = None
    payment_error = None

    if session_id and payment_type == "order" and order_id:
        order = get_object_or_404(Order, id=order_id)

        try:
            order = get_checkout_service().sync_order_payment_status(order, session_id)
        except PaymentError as exc:
            payment_error = str(exc)

    return render(
        request,
        "payments/payment_result.html",
        {
            "title": "Оплата прошла успешно",
            "message": "Платёж был успешно обработан через Stripe.",
            "session_id": session_id,
            "order": order,
            "payment_error": payment_error,
        },
    )


@require_GET
def cancel_page(request):
    return render(
        request,
        "payments/payment_result.html",
        {
            "title": "Оплата отменена",
            "message": "Платёж был отменён. Вы можете вернуться к товару или заказу и попробовать снова.",
            "session_id": None,
            "order": None,
            "payment_error": None,
        },
    )
