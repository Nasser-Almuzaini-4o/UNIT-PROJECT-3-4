from django.urls import path

from . import views
# App namespace
app_name = "auctions"


# Auction routes
urlpatterns = [
    path("", views.auction_list_view, name="list"),
    path("create/<int:asset_id>/", views.create_view, name="create"),
    path("my-bids/", views.my_bids_view, name="my_bids"),
    path("<int:pk>/", views.auction_detail_view, name="detail"),
    path("<int:pk>/bid/", views.bid_view, name="bid"),
    path("<int:pk>/decision/", views.decision_view, name="decision"),
    path("<int:pk>/cancel/", views.cancel_view, name="cancel"),
]