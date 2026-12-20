from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode
from cloudinary.exceptions import Error as CloudinaryError
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import verified_institution_required
from accounts.services import get_institution, is_verified_institution
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from . import ai, services
from .forms import AssetForm, AssetImagesForm
from .models import Asset, Category

S = Asset.Status
FORM_ERROR = "تعذر الحفظ. راجع الحقول المحددة."
UPLOAD_ERROR = "تعذر رفع الصور الآن. حاول مرة أخرى."

SORTS = {
    "newest": ("الأحدث", "-created_at"),
    "price_asc": ("السعر: من الأقل", "list_price"),
    "price_desc": ("السعر: من الأعلى", "-list_price"),
}


def _decimal(value):
    try:
        number = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return None
    return number if number >= 0 else None


# ---------------------------------------------------------------- التصفح العام

def asset_list(request):
    params = request.GET
    q = params.get("q", "").strip()
    category = params.get("category", "")
    city = params.get("city", "")
    condition = params.get("condition", "")
    sale_type = params.get("sale_type", "")
    price_min = _decimal(params.get("price_min"))
    price_max = _decimal(params.get("price_max"))
    sort = params.get("sort", "newest")
    if sort not in SORTS:
        sort = "newest"

    assets = services.with_list_price(services.public_assets())
    if q:
        assets = assets.filter(Q(title__icontains=q) | Q(description__icontains=q))
    if category:
        assets = assets.filter(category__slug=category)
    if city:
        assets = assets.filter(city=city)
    if condition in Asset.Condition.values:
        assets = assets.filter(condition=condition)
    if sale_type in Asset.SaleType.values:
        assets = assets.filter(sale_type=sale_type)
    if price_min is not None:
        assets = assets.filter(list_price__gte=price_min)
    if price_max is not None:
        assets = assets.filter(list_price__lte=price_max)

    assets = (
        assets.select_related("category", "institution")
        .prefetch_related("assetimage_set")
        .order_by(SORTS[sort][1], "-pk")
    )
    page_obj = Paginator(assets, 12).get_page(params.get("page"))

    has_filters = any([q, category, city, condition, sale_type,
                       price_min is not None, price_max is not None])
    return render(request, "assets/list.html", {
        "page_obj": page_obj,
        "categories": Category.objects.all(),
        "cities": services.public_assets().order_by("city").values_list("city", flat=True).distinct(),
        "conditions": Asset.Condition.choices,
        "sale_types": Asset.SaleType.choices,
        "sorts": [(key, label) for key, (label, _) in SORTS.items()],
        "f": {
            "q": q, "category": category, "city": city, "condition": condition,
            "sale_type": sale_type, "sort": sort,
            "price_min": params.get("price_min", ""), "price_max": params.get("price_max", ""),
        },
        "has_filters": has_filters,
    })


def asset_detail(request, pk):
    asset = get_object_or_404(
        Asset.objects.select_related("category", "institution"), pk=pk
    )
    user = request.user
    is_owner = user.is_authenticated and asset.institution.user_id == user.id
    can_moderate = user.has_perm("assets.moderate_asset")
    if asset.status in (S.DRAFT, S.ARCHIVED) and not (is_owner or can_moderate):
        raise Http404

    is_seller = is_owner and is_verified_institution(user)
    auction = services.open_auction(asset) if asset.sale_type == Asset.SaleType.AUCTION else None
    return render(request, "assets/detail.html", {
        "asset": asset,
        "images": asset.assetimage_set.all(),
        "auction": auction,
        "is_owner": is_owner,
        "can_buy": (
            asset.sale_type == Asset.SaleType.DIRECT
            and asset.status == S.AVAILABLE
            and not is_owner
        ),
        "can_edit": is_seller and services.edit_block_reason(asset) is None,
        "can_publish": is_seller and asset.status == S.DRAFT and asset.sale_type == Asset.SaleType.DIRECT,
        "can_create_auction": is_seller and asset.status == S.DRAFT and asset.sale_type == Asset.SaleType.AUCTION,
        "can_remove": is_seller and services.removal_block_reason(asset) is None,
        "can_moderate": can_moderate and not is_owner and services.moderate_block_reason(asset) is None,
    })


# ---------------------------------------------------------------- إدارة أصول المؤسسة

@verified_institution_required
def my_assets(request):
    institution = get_institution(request.user)
    status = request.GET.get("status", "")
    mine = Asset.objects.filter(institution=institution)

    counts = dict(mine.values_list("status").annotate(n=Count("id")).order_by())
    tabs = [("", "الكل", sum(counts.values()))]
    tabs += [(value, label, counts.get(value, 0)) for value, label in S.choices]

    if status in S.values:
        mine = mine.filter(status=status)
    else:
        status = ""
    mine = (
        services.with_list_price(mine)
        .select_related("category")
        .prefetch_related("assetimage_set")
        .order_by("-updated_at")
    )
    page_obj = Paginator(mine, 12).get_page(request.GET.get("page"))
    return render(request, "assets/mine.html", {
        "page_obj": page_obj,
        "status": status,
        "tabs": tabs,
    })


@verified_institution_required
def asset_create(request):
    if request.method == "POST":
        form = AssetForm(request.POST)
        image_form = AssetImagesForm(request.POST, request.FILES)
        if form.is_valid() and image_form.is_valid():
            asset = form.save(commit=False)
            asset.institution = get_institution(request.user)
            asset.status = S.DRAFT
            asset.save()
            try:
                services.update_images(asset, image_form.cleaned_data["images"])
            except CloudinaryError:
                messages.warning(request, "تم حفظ الأصل كمسودة، لكن تعذر رفع الصور. أضفها من صفحة التعديل.")
                return redirect("assets:edit", pk=asset.pk)
            messages.success(request, "تم حفظ الأصل كمسودة.")
            return redirect("assets:detail", pk=asset.pk)
        messages.error(request, FORM_ERROR)
    else:
        form = AssetForm()
        image_form = AssetImagesForm()
    return render(request, "assets/form.html", {
        "form": form,
        "image_form": image_form,
        "is_edit": False,
    })


@verified_institution_required
def asset_edit(request, pk):
    asset = get_object_or_404(Asset, pk=pk, institution__user=request.user)
    reason = services.edit_block_reason(asset)
    if reason:
        messages.error(request, reason)
        return redirect("assets:detail", pk=asset.pk)

    lock_sale_type = asset.status != S.DRAFT
    if request.method == "POST":
        form = AssetForm(request.POST, instance=asset, lock_sale_type=lock_sale_type)
        image_form = AssetImagesForm(request.POST, request.FILES)
        if form.is_valid() and image_form.is_valid():
            remove_ids = [int(i) for i in request.POST.getlist("remove_images") if i.isdigit()]
            try:
                services.update_images(asset, image_form.cleaned_data["images"], remove_ids)
            except ValidationError as error:
                image_form.add_error("images", error)
            except CloudinaryError:
                messages.error(request, UPLOAD_ERROR)
            else:
                form.save()
                messages.success(request, "تم حفظ التعديلات.")
                return redirect("assets:detail", pk=asset.pk)
        messages.error(request, FORM_ERROR)
    else:
        form = AssetForm(instance=asset, lock_sale_type=lock_sale_type)
        image_form = AssetImagesForm()
    return render(request, "assets/form.html", {
        "form": form,
        "image_form": image_form,
        "asset": asset,
        "images": asset.assetimage_set.all(),
        "is_edit": True,
    })


@require_POST
@verified_institution_required
def asset_publish(request, pk):
    asset = get_object_or_404(Asset, pk=pk, institution__user=request.user)
    if asset.sale_type != Asset.SaleType.DIRECT:
        messages.error(request, "أصل المزاد يُنشر عند إنشاء المزاد.")
        return redirect("assets:detail", pk=asset.pk)
    try:
        services.publish_asset(asset)
    except ValidationError as error:
        messages.error(request, error.messages[0])
    else:
        messages.success(request, "تم نشر الأصل.")
    return redirect("assets:detail", pk=asset.pk)


@verified_institution_required
def asset_delete(request, pk):
    asset = get_object_or_404(Asset, pk=pk, institution__user=request.user)
    reason = services.removal_block_reason(asset)
    if reason:
        messages.error(request, reason)
        return redirect("assets:detail", pk=asset.pk)

    if request.method == "POST":
        try:
            result = services.delete_or_archive(asset)
        except ValidationError as error:
            messages.error(request, error.messages[0])
            return redirect("assets:detail", pk=asset.pk)
        if result == "deleted":
            messages.success(request, "تم حذف الأصل.")
        else:
            messages.success(request, "تمت أرشفة الأصل.")
        return redirect("assets:mine")

    return render(request, "assets/confirm_delete.html", {
        "asset": asset,
        "will_archive": services.has_history(asset),
    })


@login_required
@permission_required("assets.moderate_asset", raise_exception=True)
def asset_moderate(request, pk):
    asset = get_object_or_404(Asset.objects.select_related("institution"), pk=pk)
    reason = services.moderate_block_reason(asset)
    if reason:
        messages.error(request, reason)
        return redirect("assets:detail", pk=asset.pk)

    if request.method == "POST":
        try:
            services.archive_asset(asset)
        except ValidationError as error:
            messages.error(request, error.messages[0])
        else:
            messages.success(request, "تمت أرشفة الأصل.")
        return redirect("assets:detail", pk=asset.pk)

    return render(request, "assets/confirm_moderate.html", {"asset": asset})


# ---------------------------------------------------------------- اقتراح الذكاء الاصطناعي

AI_LIMIT = 10           # اقتراحات لكل مستخدم
AI_WINDOW = 60 * 60     # خلال ساعة


def _ai_error(message, status=400):
    return JsonResponse({"ok": False, "error": message}, status=status)


@require_POST
@verified_institution_required
def ai_suggest(request):
    """يحلل الصور ويرجع اقتراح الحالة والإهلاك (JSON). لا يحفظ أي شيء:
    القيم تنعبّى في الفورم، والمالك يعدّلها ويحفظ بنفسه."""
    if not ai.is_configured():
        return _ai_error(ai.MSG_NOT_CONFIGURED, 503)

    # الصور المختارة في الفورم، وإلا الصور المحفوظة (في صفحة التعديل)
    image_form = AssetImagesForm(request.POST, request.FILES)
    if not image_form.is_valid():
        return _ai_error(image_form.errors["images"][0])
    parts = ai.parts_from_uploads(image_form.cleaned_data["images"])

    asset_id = request.POST.get("asset", "")
    if not parts and asset_id.isdigit():
        asset = get_object_or_404(Asset, pk=asset_id, institution__user=request.user)
        reason = services.edit_block_reason(asset)
        if reason:
            return _ai_error(reason)
        parts = ai.parts_from_asset(asset)
        if not parts and asset.assetimage_set.exists():
            return _ai_error(ai.MSG_FAILED, 502)
    if not parts:
        return _ai_error(ai.MSG_NO_IMAGES)

    limit_key = f"ai_suggest:user:{request.user.pk}"
    used = cache.get(limit_key, 0)
    if used >= AI_LIMIT:
        return _ai_error("وصلت للحد الأقصى من الاقتراحات، حاول بعد ساعة.", 429)
    cache.set(limit_key, used + 1, AI_WINDOW)  # كل اتصال ينحسب حتى لو فشل (التكلفة)

    category = Category.objects.filter(pk=request.POST.get("category") or None).first()
    try:
        suggestion = ai.suggest_condition(
            parts,
            title=request.POST.get("title", "")[:200],
            category=category.name if category else "",
            description=request.POST.get("description", "")[:2000],
        )
    except ValidationError as error:
        return _ai_error(error.messages[0], 502)

    return JsonResponse({
        "ok": True,
        **suggestion,
        "condition_label": Asset.Condition(suggestion["condition"]).label,
    })



# ---------------------------------------------------------------- المفضلة

def _wants_json(request):
    return "application/json" in request.headers.get("Accept", "")


def _safe_next(request, fallback):
    next_url = request.POST.get("next") or request.GET.get("next") or ""
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return next_url
    return fallback


@require_POST
def favorite_toggle(request, pk):
    asset = get_object_or_404(Asset.objects.select_related("institution"), pk=pk)
    back = _safe_next(request, reverse("assets:detail", args=[asset.pk]))

    if not request.user.is_authenticated:
        if _wants_json(request):
            return JsonResponse({"ok": False, "error": "سجّل الدخول لاستخدام المفضلة."}, status=401)
        return redirect(f"{reverse('accounts:login')}?{urlencode({'next': back})}")

    try:
        is_favorite = services.toggle_favorite(request.user, asset)
    except ValidationError as error:
        if _wants_json(request):
            return JsonResponse({"ok": False, "error": error.messages[0]}, status=400)
        messages.error(request, error.messages[0])
        return redirect(back)

    if _wants_json(request):
        return JsonResponse({
            "ok": True,
            "asset": asset.pk,
            "is_favorite": is_favorite,
            "count": services.favorites_count(request.user),
        })
    messages.success(request, "أُضيف إلى المفضلة." if is_favorite else "أُزيل من المفضلة.")
    return redirect(back)


@login_required
def favorites(request):
    assets = (
        services.with_list_price(services.favorite_assets(request.user))
        .select_related("category", "institution")
        .prefetch_related("assetimage_set")
    )
    page_obj = Paginator(assets, 12).get_page(request.GET.get("page"))
    return render(request, "assets/favorites.html", {"page_obj": page_obj})