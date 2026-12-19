from datetime import timedelta

from django.apps import apps
from django.shortcuts import render, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from django.templatetags.static import static
# Theme cookie settings
THEME_COOKIE = "mode"
ONE_YEAR = 60 * 60 * 24 * 365

# Home settings
HERO_IMAGE_URL = "main/images/hero.jpg"
ENDING_SOON = timedelta(hours=24)
HOME_AUCTIONS_LIMIT = 5
HOME_ASSETS_LIMIT = 8
HOME_CATEGORIES_LIMIT = 12


# Model lookup (None until the app defines it)
def get_model_or_none(app_label, model_name):
    try:
        return apps.get_model(app_label, model_name)
    except LookupError:
        return None


# Cover images by asset id
def get_cover_images(asset_ids):
    AssetImage = get_model_or_none("assets", "AssetImage")
    if AssetImage is None or not asset_ids:
        return {}

    covers = {}
    images = AssetImage.objects.filter(asset_id__in=asset_ids).order_by("asset_id", "order", "pk")
    for image in images:
        covers.setdefault(image.asset_id, image.image.url)
    return covers


# Platform stats
def get_home_stats(Asset, Auction, InstitutionProfile):
    return [
        {
            "icon": "gavel",
            "label": "إجمالي المزادات",
            "value": Auction.objects.count() if Auction else None,
        },
        {
            "icon": "package",
            "label": "أصول معروضة",
            "value": Asset.objects.filter(status="available").count() if Asset else None,
        },
        {
            "icon": "building-2",
            "label": "مؤسسات موثقة",
            "value": InstitutionProfile.objects.filter(status="verified").count()
            if InstitutionProfile else None,
        },
        {
            "icon": "recycle",
            "label": "أصول أُعيد استخدامها",
            "value": Asset.objects.filter(status="sold").count() if Asset else None,
        },
    ]


# Home page
def home_view(request):
    # Models
    Asset = get_model_or_none("assets", "Asset")
    Category = get_model_or_none("assets", "Category")
    Auction = get_model_or_none("auctions", "Auction")
    InstitutionProfile = get_model_or_none("accounts", "InstitutionProfile")
    now = timezone.now()

    # Categories
    categories = Category.objects.order_by("name")[:HOME_CATEGORIES_LIMIT] if Category else []

    # Auctions ending soon
    ending_auctions = []
    if Auction:
        ending_auctions = list(
            Auction.objects.filter(
                status__in=["scheduled", "active"],
                starts_at__lte=now,
                ends_at__gt=now,
            )
            .select_related("asset__institution", "asset__category")
            .order_by("ends_at")[:HOME_AUCTIONS_LIMIT]
        )

    # Latest direct-sale assets
    latest_assets = []
    if Asset:
        latest_assets = list(
            Asset.objects.filter(status="available", sale_type="direct")
            .select_related("institution", "category")
            .order_by("-created_at")[:HOME_ASSETS_LIMIT]
        )

    # Card extras (cover image, ending soon)
    asset_ids = [auction.asset_id for auction in ending_auctions] + [asset.pk for asset in latest_assets]
    covers = get_cover_images(asset_ids)

    for auction in ending_auctions:
        auction.cover_url = covers.get(auction.asset_id, "")
        auction.ending_soon = auction.ends_at - now <= ENDING_SOON

    for asset in latest_assets:
        asset.cover_url = covers.get(asset.pk, "")

    # Render
    context = {
        "hero_image_url": static(HERO_IMAGE_URL),
        "stats": get_home_stats(Asset, Auction, InstitutionProfile),
        "categories": categories,
        "ending_auctions": ending_auctions,
        "latest_assets": latest_assets,
    }
    return render(request, "main/home.html", context)


# Theme toggle
def mode_view(request):
    # Switch mode
    current_mode = request.COOKIES.get(THEME_COOKIE, "light")
    new_mode = "light" if current_mode == "dark" else "dark"

    # Safe redirect target
    next_url = request.GET.get("next", "")
    is_safe = url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    )
    if not is_safe:
        next_url = reverse("main:home")

    # Save cookie and redirect
    response = redirect(next_url)
    response.set_cookie(THEME_COOKIE, new_mode, max_age=ONE_YEAR, samesite="Lax")
    return response