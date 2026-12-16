from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Asset

S = Asset.Status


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
    فحص المزادات المجدولة أو الجارية يتم في الـ View قبل الاستدعاء."""
    updated = Asset.objects.filter(pk=asset.pk).exclude(
        status__in=[S.RESERVED, S.SOLD]
    ).update(status=S.ARCHIVED, updated_at=timezone.now())
    if not updated:
        raise ValidationError("لا يمكن أرشفة أصل محجوز أو مباع.")
    asset.status = S.ARCHIVED




def public_assets():
    """الأصول الظاهرة للعامة: available فقط، بدون الأصول التي مزادها بانتظار قرار البائع.
    تعمل قبل وبعد وجود موديل Auction."""
    from django.apps import apps

    qs = Asset.objects.filter(status=S.AVAILABLE)
    try:
        apps.get_model("auctions", "Auction")
    except LookupError:
        return qs
    return qs.exclude(auction__status="awaiting_decision")