from django.urls import path

from . import views


# App namespace
app_name = "invoices"


# Invoice routes
urlpatterns = [
    path("<int:pk>/", views.invoice_detail_view, name="detail"),
    path("<int:pk>/download/", views.invoice_download_view, name="download"),
    path("order/<int:order_id>/issue/", views.issue_view, name="issue"),
]