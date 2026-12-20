from django import template

from assets.models import Favorite
from assets.services import FAVORITE_HIDDEN

register = template.Library()


def _favorite_ids(request):
    """أرقام أصول مفضلة المستخدم، باستعلام واحد لكل طلب مهما كثرت البطاقات."""
    if request is None or not request.user.is_authenticated:
        return set()
    if not hasattr(request, "_favorite_ids"):
        request._favorite_ids = set(
            Favorite.objects.filter(user=request.user).values_list("asset_id", flat=True)
        )
    return request._favorite_ids


@register.inclusion_tag("assets/partials/favorite_button.html", takes_context=True)
def favorite_button(context, asset, label=False):
    """زر القلب. label=True يعرض نصاً بجانب القلب (صفحة الأصل)."""
    request = context.get("request")
    user = getattr(request, "user", None)
    is_owner = bool(user and user.is_authenticated and asset.institution.user_id == user.id)
    return {
        "asset": asset,
        "show": not is_owner and asset.status not in FAVORITE_HIDDEN,
        "is_favorite": asset.pk in _favorite_ids(request),
        "is_authenticated": bool(user and user.is_authenticated),
        "label": label,
        "next": f"{request.get_full_path()}#asset-{asset.pk}" if request else "",
        "csrf_token": context.get("csrf_token"),
    }


@register.simple_tag(takes_context=True)
def favorites_count(context):
    """عدد أصول المفضلة الظاهرة (لشارة الـ navbar)."""
    request = context.get("request")
    if request is None or not request.user.is_authenticated:
        return 0
    if not hasattr(request, "_favorites_count"):
        request._favorites_count = (
            Favorite.objects.filter(user=request.user)
            .exclude(asset__status__in=FAVORITE_HIDDEN)
            .count()
        )
    return request._favorites_count