from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max, OuterRef, ProtectedError, Subquery
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import Asset, AssetImage, Favorite
S = Asset.Status


# ---------------------------------------------------------------- عقد الحالات (القسم 11)

def publish_asset(asset):
    """مسودة -> معروض. يستخدمه assets:publish و auctions:create. يحتاج صورة واحدة على الأقل."""
    if not asset.assetimage_set.exists():
        raise ValidationError("أضف صورة واحدة على الأقل قبل النشر.")
    updated = Asset.objects.filter(pk=asset.pk, status=S.DRAFT).update(
        status=S.AVAILABLE, updated_at=timezone.now()
    )
    if not updated:
        raise ValidationError("لا يمكن نشر الأصل إلا وهو مسودة.")
    asset.status = S.AVAILABLE


def reserve_asset(asset):
    """معروض -> محجوز بتحديث مشروط. ترجع False إذا سبقك أحد."""
    updated = Asset.objects.filter(pk=asset.pk, status=S.AVAILABLE).update(
        status=S.RESERVED, updated_at=timezone.now()
    )
    if updated:
        asset.status = S.RESERVED
    return bool(updated)


def release_asset(asset, new_status):
    """محجوز أو معروض -> available أو draft (انتهاء مهلة، إلغاء، مزاد بلا مزايدات أو مرفوض)."""
    if new_status not in (S.AVAILABLE, S.DRAFT):
        raise ValueError("new_status يجب أن تكون available أو draft")
    updated = Asset.objects.filter(
        pk=asset.pk, status__in=[S.AVAILABLE, S.RESERVED]
    ).update(status=new_status, updated_at=timezone.now())
    if updated:
        asset.status = new_status
    return bool(updated)


def mark_sold(asset):
    """محجوز -> مباع. يُستدعى داخل transaction الدفع، والخطأ يلغي الـ transaction."""
    updated = Asset.objects.filter(pk=asset.pk, status=S.RESERVED).update(
        status=S.SOLD, updated_at=timezone.now()
    )
    if not updated:
        raise ValidationError("لا يمكن بيع أصل غير محجوز.")
    asset.status = S.SOLD


def archive_asset(asset):
    """أي حالة -> مؤرشف، ما عدا المحجوز والمباع.
    فحص المزادات المفتوحة يتم قبل الاستدعاء (removal_block_reason / moderate_block_reason)."""
    updated = Asset.objects.filter(pk=asset.pk).exclude(
        status__in=[S.RESERVED, S.SOLD]
    ).update(status=S.ARCHIVED, updated_at=timezone.now())
    if not updated:
        raise ValidationError("لا يمكن أرشفة أصل محجوز أو مباع.")
    asset.status = S.ARCHIVED


# ---------------------------------------------------------------- الاستعلامات العامة

def _auction_model():
    from auctions.models import Auction  # داخل الدالة لتفادي الاستيراد الدائري

    return Auction


def public_assets():
    """الأصول الظاهرة للعامة: available فقط، بدون الأصول التي مزادها بانتظار قرار البائع."""
    Auction = _auction_model()
    return Asset.objects.filter(status=S.AVAILABLE).exclude(
        auction__status=Auction.Status.AWAITING_DECISION
    )


def with_list_price(queryset):
    """يضيف list_price: السعر الثابت للبيع المباشر، أو سعر بداية المزاد المجدول أو الجاري.
    يُستخدم للعرض والفلترة والترتيب بالسعر (القسم 4.2)."""
    Auction = _auction_model()
    open_start = (
        Auction.objects.filter(
            asset=OuterRef("pk"),
            status__in=[Auction.Status.SCHEDULED, Auction.Status.ACTIVE],
        )
        .order_by("-created_at")
        .values("start_price")[:1]
    )
    return queryset.annotate(list_price=Coalesce("direct_price", Subquery(open_start)))


def open_auction(asset):
    """المزاد المفتوح للأصل (مجدول أو جارٍ أو بانتظار القرار)، أو None."""
    Auction = _auction_model()
    return (
        asset.auction_set.filter(status__in=Auction.OPEN_STATUSES)
        .order_by("-created_at")
        .first()
    )


def has_history(asset):
    """True إذا كان للأصل أي مزاد (حتى الملغى) أو أي طلب؛ عندها يُؤرشف بدل الحذف."""
    if asset.auction_set.exists():
        return True
    try:
        Order = apps.get_model("orders", "Order")
    except LookupError:
        return False
    return Order.objects.filter(asset=asset).exists()


# ---------------------------------------------------------------- قواعد العمل (القسم 4.2)

def edit_block_reason(asset):
    """سبب منع التعديل، أو None إذا كان التعديل مسموحاً."""
    if asset.status in (S.RESERVED, S.SOLD, S.ARCHIVED):
        return "لا يمكن تعديل أصل محجوز أو مباع أو مؤرشف."
    Auction = _auction_model()
    if asset.auction_set.filter(status__in=Auction.OPEN_STATUSES, bid__isnull=False).exists():
        return "لا يمكن تعديل أصل في مزاد عليه مزايدات."
    return None


def removal_block_reason(asset):
    """سبب منع الحذف أو الأرشفة من المالك، أو None."""
    if asset.status in (S.RESERVED, S.SOLD):
        return "لا يمكن حذف أو أرشفة أصل محجوز أو مباع."
    if asset.status == S.ARCHIVED:
        return "الأصل مؤرشف بالفعل."
    if open_auction(asset):
        return "للأصل مزاد مفتوح. ألغِ المزاد أولاً."
    return None


def moderate_block_reason(asset):
    """سبب منع الأرشفة الإدارية (assets:moderate)، أو None."""
    if asset.status in (S.RESERVED, S.SOLD):
        return "لا يمكن أرشفة أصل محجوز أو مباع."
    if asset.status == S.ARCHIVED:
        return "الأصل مؤرشف بالفعل."
    if open_auction(asset):
        return "للأصل مزاد مفتوح. يُلغى المزاد أولاً من صفحة المزاد."
    return None


def delete_or_archive(asset):
    """يحذف الأصل نهائياً إذا لم يكن له تاريخ، وإلا يؤرشفه. ترجع "deleted" أو "archived"."""
    reason = removal_block_reason(asset)
    if reason:
        raise ValidationError(reason)
    if has_history(asset):
        archive_asset(asset)
        return "archived"
    try:
        with transaction.atomic():
            asset.delete()
    except ProtectedError:
        archive_asset(asset)
        return "archived"
    return "deleted"


# ---------------------------------------------------------------- الصور

def update_images(asset, new_files=(), remove_ids=()):
    """يضيف صوراً جديدة ويحذف المحددة. الأصل غير المسودة لا يبقى بدون صورة.
    الرفع أولاً، فإذا فشل الرفع لا تُحذف الصور القديمة."""
    to_remove = asset.assetimage_set.filter(pk__in=remove_ids)
    remaining = asset.assetimage_set.count() - to_remove.count() + len(new_files)
    if asset.status != S.DRAFT and remaining < 1:
        raise ValidationError("يجب أن يبقى للأصل المنشور صورة واحدة على الأقل.")

    last = asset.assetimage_set.aggregate(m=Max("order"))["m"]
    next_order = 0 if last is None else last + 1
    for offset, file in enumerate(new_files):
        AssetImage.objects.create(asset=asset, image=file, order=next_order + offset)




# ---------------------------------------------------------------- المفضلة

FAVORITE_HIDDEN = (S.DRAFT, S.ARCHIVED)  # أصول لا تظهر في المفضلة (غير منشورة أو مؤرشفة)


def favorite_block_reason(user, asset):
    """سبب يمنع إضافة الأصل للمفضلة، أو None."""
    if asset.status in FAVORITE_HIDDEN:
        return "هذا الأصل غير متاح."
    if asset.institution.user_id == user.id:
        return "لا يمكنك إضافة أصلك إلى المفضلة."
    return None


def toggle_favorite(user, asset):
    """يضيف الأصل للمفضلة أو يشيله. ترجع True إذا صار في المفضلة.
    الإزالة مسموحة دائماً، والإضافة حسب favorite_block_reason."""
    deleted, _ = Favorite.objects.filter(user=user, asset=asset).delete()
    if deleted:
        return False
    reason = favorite_block_reason(user, asset)
    if reason:
        raise ValidationError(reason)
    Favorite.objects.get_or_create(user=user, asset=asset)
    return True


def favorite_assets(user):
    """أصول مفضلة المستخدم الظاهرة، الأحدث إضافة أولاً."""
    added_at = Favorite.objects.filter(user=user, asset=OuterRef("pk")).values("created_at")[:1]
    return (
        Asset.objects.filter(favorited_by__user=user)
        .exclude(status__in=FAVORITE_HIDDEN)
        .annotate(favorited_at=Subquery(added_at))
        .order_by("-favorited_at")
    )


def favorites_count(user):
    if not user.is_authenticated:
        return 0
    return Favorite.objects.filter(user=user).exclude(asset__status__in=FAVORITE_HIDDEN).count()