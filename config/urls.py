from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Администрирование магазина"
admin.site.site_title = "Stripe Shop"
admin.site.index_title = "Панель управления"


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("payments.urls")),
]
