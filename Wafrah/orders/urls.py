from django.urls import path

from . import views


# App namespace
app_name = "orders"


# Order routes
urlpatterns = [
    path("", views.order_list_view, name="list"),
    path("sales/", views.sales_view, name="sales"),
    path("buy/<int:asset_id>/", views.buy_view, name="buy"),
    path("<int:pk>/", views.order_detail_view, name="detail"),
    path("<int:pk>/cancel/", views.cancel_view, name="cancel"),
    path("<int:pk>/received/", views.received_view, name="received"),
    path("<int:pk>/pay/", views.pay_view, name="pay"),
    path("payment/callback/<int:pk>/", views.payment_callback_view, name="payment_callback"),
]