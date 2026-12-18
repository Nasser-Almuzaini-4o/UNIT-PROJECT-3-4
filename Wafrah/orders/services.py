import logging
import re
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Order, Payment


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


# ==========================================================
# Payments (Moyasar, test mode)
# ==========================================================

# Moyasar settings
MOYASAR_PAYMENT_URL = "https://api.moyasar.com/v1/payments/{id}"
MOYASAR_TIMEOUT = 15
MOYASAR_ID_PATTERN = re.compile(r"^[A-Za-z0-9-]{1,64}$")

# Payment messages (section 12)
MSG_GATEWAY_DOWN = "تعذر الاتصال ببوابة الدفع. لم تتغير حالة الطلب، حاول مرة أخرى."
MSG_PAYMENT_FAILED = "لم تتم عملية الدفع. حالة الطلب: بانتظار الدفع، حاول مرة أخرى."
MSG_PAYMENT_PENDING = "لم تكتمل عملية الدفع بعد. حالة الطلب: بانتظار الدفع، حاول مرة أخرى."
MSG_MISMATCH = "بيانات الدفع لا تطابق الطلب، ولم يُعتمد الدفع."
MSG_NEEDS_REFUND = "تم خصم المبلغ لكن الطلب لم يعد بانتظار الدفع، وسُجلت العملية للاسترجاع."
MSG_OTHER_ORDER = "عملية الدفع هذه مرتبطة بطلب آخر."


# Fetch payment from Moyasar (server side, secret key)
def fetch_payment(moyasar_id):
    import requests

    if not moyasar_id or not MOYASAR_ID_PATTERN.match(moyasar_id):
        raise ValidationError("معرّف عملية الدفع غير صالح.")
    if not settings.MOYASAR_SECRET_KEY:
        raise ValidationError("بوابة الدفع غير مهيأة. أضف مفاتيح ميسر في ملف .env.")

    try:
        response = requests.get(
            MOYASAR_PAYMENT_URL.format(id=moyasar_id),
            auth=(settings.MOYASAR_SECRET_KEY, ""),
            timeout=MOYASAR_TIMEOUT,
        )
    except requests.RequestException:
        raise ValidationError(MSG_GATEWAY_DOWN)

    if response.status_code == 404:
        raise ValidationError("لم يتم العثور على عملية الدفع.")
    if response.status_code != 200:
        raise ValidationError(MSG_GATEWAY_DOWN)

    try:
        return response.json()
    except ValueError:
        raise ValidationError(MSG_GATEWAY_DOWN)


# Record a non-accepted payment (failed or needs refund)
def record_payment(order, moyasar_id, data, status):
    amount = Decimal(data.get("amount") or 0) / 100
    try:
        Payment.objects.get_or_create(
            moyasar_id=moyasar_id,
            defaults={"order": order, "amount": amount, "status": status},
        )
    except IntegrityError:
        pass


# Already recorded payment (callback opened twice)
def check_recorded_payment(order, moyasar_id):
    payment = Payment.objects.filter(moyasar_id=moyasar_id).first()
    if payment is None:
        return False

    if payment.order_id != order.pk:
        raise ValidationError(MSG_OTHER_ORDER)
    if payment.status == Payment.Status.PAID:
        return True
    if payment.status == Payment.Status.NEEDS_REFUND:
        raise ValidationError(MSG_NEEDS_REFUND)
    raise ValidationError(MSG_PAYMENT_FAILED)

# Invoice after payment (runs after commit; failure never cancels payment)
def deliver_invoice(order):
    from invoices.services import issue_and_send

    invoice, sent = issue_and_send(order)
    order.invoice_issued = invoice is not None
    order.invoice_emailed = sent

# Confirm payment (contract)
def confirm_payment(order, moyasar_id):
    from assets.services import mark_sold

    # Same payment again: show result only
    if check_recorded_payment(order, moyasar_id):
        order.refresh_from_db()
        return order

    # Verify with Moyasar
    data = fetch_payment(moyasar_id)
    status = data.get("status")

    # Failed or not completed
    if status == "failed":
        record_payment(order, moyasar_id, data, Payment.Status.FAILED)
        raise ValidationError(MSG_PAYMENT_FAILED)
    if status != "paid":
        raise ValidationError(MSG_PAYMENT_PENDING)

    # Payment belongs to this order
    if data.get("description") != order.number:
        raise ValidationError(MSG_MISMATCH)

    # Amount and currency (changed in browser = not accepted)
    if data.get("amount") != order.amount_halalas or data.get("currency") != "SAR":
        record_payment(order, moyasar_id, data, Payment.Status.NEEDS_REFUND)
        raise ValidationError(MSG_MISMATCH)

    # Order no longer payable
    order.refresh_from_db()
    if not order.is_payable:
        record_payment(order, moyasar_id, data, Payment.Status.NEEDS_REFUND)
        raise ValidationError(MSG_NEEDS_REFUND)

    # Accept: payment, order paid, asset sold
    try:
        with transaction.atomic():
            Payment.objects.create(
                order=order, moyasar_id=moyasar_id, amount=order.amount, status=Payment.Status.PAID
            )
            change_status(order, Order.Status.PAID, paid_at=timezone.now())
            mark_sold(order.asset)
            transaction.on_commit(lambda: deliver_invoice(order), robust=True)
    except IntegrityError:
        # Recorded by a parallel request
        if check_recorded_payment(order, moyasar_id):
            order.refresh_from_db()
            return order
        raise ValidationError(MSG_PAYMENT_FAILED)
    except ValidationError:
        record_payment(order, moyasar_id, data, Payment.Status.NEEDS_REFUND)
        raise ValidationError(MSG_NEEDS_REFUND)

    return order