from django.urls import path

from . import views

app_name = "assets"

urlpatterns = [
    path("", views.asset_list, name="list"),
    path("mine/", views.my_assets, name="mine"),
    path("favorites/", views.favorites, name="favorites"),
    path("new/", views.asset_create, name="create"),
    path("<int:pk>/", views.asset_detail, name="detail"),
    path("<int:pk>/edit/", views.asset_edit, name="edit"),
    path("<int:pk>/publish/", views.asset_publish, name="publish"),
    path("<int:pk>/delete/", views.asset_delete, name="delete"),
    path("<int:pk>/moderate/", views.asset_moderate, name="moderate"),
    path("<int:pk>/favorite/", views.favorite_toggle, name="favorite_toggle"),
    path("ai/suggest/", views.ai_suggest, name="ai_suggest"),
]