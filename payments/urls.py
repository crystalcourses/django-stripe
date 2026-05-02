from django.urls import path

from payments import views

urlpatterns = [
    path("", views.index, name="index"),
    path("item/<int:item_id>/", views.item_detail, name="item_detail"),
    path("buy/<int:item_id>/", views.buy_item, name="buy_item"),
    path("order/<int:order_id>/", views.order_detail, name="order_detail"),
    path("buy-order/<int:order_id>/", views.buy_order, name="buy_order"),
    path("success/", views.success_page, name="success_page"),
    path("cancel/", views.cancel_page, name="cancel_page"),
]
