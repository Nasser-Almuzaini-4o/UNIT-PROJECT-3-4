import logging
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Order


logger = logging.getLogger(__name__)

# Business settings
PAYMENT_WINDOWS = {
    Order.Source.AUCTION: timedelta(hours=48),
    Order.Source.DIRECT: timedelta(minutes=30),
}

# Allowed status transitions (section 5)
TRANSITIONS = {
    Order.Status.PENDING_PAYMENT: (
        Order.Status.PAID,
        Order.Status.EXPIRED,
        Order.Status.CANCELLED,
    ),
    Order.Status.PAID: (Order.Status.COMPLETED,),
}


# Order number (WF-YYYY-NNNNNN)
def build_order_number(order):
    year = timezone.localtime(order.created_at).year
    return f"WF-{year}-{order.pk:06d}"


# Conditional status change with transition check
def change_status(order, new_status, **extra):
    if new_status not in TRANSITIONS.get(order.status, ()):
        raise ValidationError("لا يمكن تغيير حالة الطلب بهذه الطريقة.")

    updated = Order.objects.filter(pk=order.pk, status=order.status).update(
        status=new_status, **extra
    )
    if not updated:
        raise ValidationError("تغيّرت حالة الطلب، حدّث الصفحة.")

    order.status = new_status
    for field, value in extra.items():
        setattr(order, field, value)
    return order


# Release asset by order source (4.5)
def release_order_asset(order):
    from assets.models import Asset
    from assets.services import release_asset

    new_status = Asset.Status.DRAFT if order.source == Order.Source.AUCTION else Asset.Status.AVAILABLE
    release_asset(order.asset, new_status)


# Create order (contract): asset must be reserved first
def create_order(buyer, asset, amount, source, auction=None):
    from assets.models import Asset

    # Reserved check (fresh from database)
    if not Asset.objects.filter(pk=asset.pk, status=Asset.Status.RESERVED).exists():
        raise ValidationError("يجب حجز الأصل قبل إنشاء الطلب.")

    # Save order and number
    try:
        with transaction.atomic():
            order = Order.objects.create(
                buyer=buyer,
                seller=asset.institution,
                asset=asset,
                auction=auction,
                amount=amount,
                source=source,
                expires_at=timezone.now() + PAYMENT_WINDOWS[source],
            )
            order.number = build_order_number(order)
            order.save(update_fields=["number"])
    except IntegrityError:
        raise ValidationError("عذراً، الأصل لم يعد متاحاً.")

    return order


# Direct purchase: reserve and create in one transaction (4.4)
def buy_direct(buyer, asset):
    from accounts.services import get_institution
    from assets.models import Asset
    from assets.services import reserve_asset

    # Rules
    if asset.sale_type != Asset.SaleType.DIRECT:
        raise ValidationError("هذا الأصل غير متاح للبيع المباشر.")
    institution = get_institution(buyer)
    if institution is not None and institution.pk == asset.institution_id:
        raise ValidationError("لا يمكنك شراء أصل مؤسستك.")
    if not asset.direct_price:
        raise ValidationError("هذا الأصل بدون سعر بيع.")

    # Reserve and create
    with transaction.atomic():
        if not reserve_asset(asset):
            raise ValidationError("عذراً، الأصل لم يعد متاحاً.")
        return create_order(buyer, asset, asset.direct_price, Order.Source.DIRECT)


# Buyer cancels before payment (4.5)
def cancel_order(order):
    if order.status != Order.Status.PENDING_PAYMENT:
        raise ValidationError("لا يمكن إلغاء الطلب بعد الدفع أو بعد انتهاء المهلة.")

    with transaction.atomic():
        change_status(order, Order.Status.CANCELLED)
        release_order_asset(order)
    return order


# Expire unpaid orders (contract)
def expire_orders():
    expired = 0
    overdue = Order.objects.filter(
        status=Order.Status.PENDING_PAYMENT, expires_at__lte=timezone.now()
    ).select_related("asset")

    for order in overdue:
        try:
            with transaction.atomic():
                change_status(order, Order.Status.EXPIRED)
                release_order_asset(order)
            expired += 1
        except ValidationError as error:
            logger.warning("Order %s not expired: %s", order.pk, error.messages)

    return expired


# Buyer confirms pickup (4.6)
def mark_received(order):
    if order.status != Order.Status.PAID:
        raise ValidationError("يمكن تأكيد الاستلام بعد الدفع فقط.")
    return change_status(order, Order.Status.COMPLETED)