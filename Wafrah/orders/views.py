from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_POST

from accounts.decorators import verified_institution_required
from accounts.services import get_institution
from assets.models import Asset
from auctions.services import close_expired_auctions

from .models import Order
from .services import (
    PAYMENT_WINDOWS,
    buy_direct,
    cancel_order,
    confirm_payment,
    expire_orders,
    mark_received,
)
from django.conf import settings


# List settings
PER_PAGE = 12
STATUS_FILTERS = [
    ("", "الكل", ()),
    ("pending", "بانتظار الدفع", (Order.Status.PENDING_PAYMENT,)),
    ("paid", "مدفوعة", (Order.Status.PAID,)),
    ("completed", "مكتملة", (Order.Status.COMPLETED,)),
    ("closed", "منتهية وملغاة", (Order.Status.EXPIRED, Order.Status.CANCELLED)),
]
STATUS_TABS = [(key, label) for key, label, _ in STATUS_FILTERS]


# Fresh auction and order states (section 11)
def refresh_states():
    close_expired_auctions()
    expire_orders()


# Asset page (falls back to home until assets pages exist)
def asset_page_url(asset):
    try:
        return reverse("assets:detail", args=[asset.pk])
    except NoReverseMatch:
        return reverse("main:home")


# Status filter and pagination
def paginate_orders(request, orders):
    statuses = {key: values for key, _, values in STATUS_FILTERS}
    status = request.GET.get("status", "")
    if status not in statuses:
        status = ""
    if statuses[status]:
        orders = orders.filter(status__in=statuses[status])
    page_obj = Paginator(orders, PER_PAGE).get_page(request.GET.get("page"))
    return page_obj, status


# Direct purchase (confirm, then POST)
@login_required
def buy_view(request, asset_id):
    refresh_states()
    asset = get_object_or_404(
        Asset.objects.select_related("institution", "category"),
        pk=asset_id,
        sale_type=Asset.SaleType.DIRECT,
    )

    # Submit
    if request.method == "POST":
        try:
            order = buy_direct(request.user, asset)
        except ValidationError as error:
            messages.error(request, error.messages[0])
            return redirect(asset_page_url(asset))
        messages.success(request, "تم حجز الأصل. راجع مهلة الدفع الموضحة في تفاصيل الطلب.")
        return redirect("orders:detail", pk=order.pk)

    # Pre-check on GET
    institution = get_institution(request.user)
    if institution is not None and institution.pk == asset.institution_id:
        messages.error(request, "لا يمكنك شراء أصل مؤسستك.")
        return redirect(asset_page_url(asset))
    if asset.status != Asset.Status.AVAILABLE:
        messages.error(request, "عذراً، الأصل لم يعد متاحاً.")
        return redirect(asset_page_url(asset))

    # Confirm page
    context = {
        "asset": asset,
        "asset_url": asset_page_url(asset),
        "payment_minutes": int(PAYMENT_WINDOWS[Order.Source.DIRECT].total_seconds() // 60),
    }
    return render(request, "orders/buy.html", context)


# Buyer orders
@login_required
def order_list_view(request):
    refresh_states()
    orders = Order.objects.filter(buyer=request.user).select_related("asset", "seller")
    page_obj, status = paginate_orders(request, orders)
    context = {"page_obj": page_obj, "status": status, "status_tabs": STATUS_TABS}
    return render(request, "orders/list.html", context)


# Institution sales
@verified_institution_required
def sales_view(request):
    refresh_states()
    institution = get_institution(request.user)
    orders = Order.objects.filter(seller=institution).select_related("asset", "buyer")
    page_obj, status = paginate_orders(request, orders)
    context = {"page_obj": page_obj, "status": status, "status_tabs": STATUS_TABS}
    return render(request, "orders/sales.html", context)


# Order detail (buyer or seller only)
@login_required
def order_detail_view(request, pk):
    refresh_states()
    user = request.user
    order = get_object_or_404(
        Order.objects.select_related("asset__category", "seller", "buyer", "auction", "invoice"),
        Q(buyer=user) | Q(seller__user=user),
        pk=pk,
    )

    # Role and actions
    is_buyer = order.buyer_id == user.id
    context = {
        "order": order,
        "is_buyer": is_buyer,
        "can_pay": is_buyer and order.is_payable,
        "can_cancel": is_buyer and order.status == Order.Status.PENDING_PAYMENT,
        "can_confirm": is_buyer and order.status == Order.Status.PAID,
        "show_contacts": order.status in (Order.Status.PAID, Order.Status.COMPLETED),
        "payments": order.payment_set.all(),
        "invoice": getattr(order, "invoice", None),
        "can_invoice": order.status in (Order.Status.PAID, Order.Status.COMPLETED),
    }
    return render(request, "orders/detail.html", context)


# Cancel order (buyer, before payment)
@login_required
def cancel_view(request, pk):
    refresh_states()
    order = get_object_or_404(Order.objects.select_related("asset"), pk=pk, buyer=request.user)

    # Submit
    if request.method == "POST":
        try:
            cancel_order(order)
        except ValidationError as error:
            messages.error(request, error.messages[0])
        else:
            messages.success(request, "تم إلغاء الطلب. حالة الطلب: ملغى.")
        return redirect("orders:detail", pk=order.pk)

    # Pre-check on GET
    if order.status != Order.Status.PENDING_PAYMENT:
        messages.error(request, "لا يمكن إلغاء الطلب بعد الدفع أو بعد انتهاء المهلة.")
        return redirect("orders:detail", pk=order.pk)

    # Confirm page
    return render(request, "orders/cancel.html", {"order": order})


# Confirm pickup (buyer, POST only)
@login_required
@require_POST
def received_view(request, pk):
    order = get_object_or_404(Order, pk=pk, buyer=request.user)
    try:
        mark_received(order)
    except ValidationError as error:
        messages.error(request, error.messages[0])
    else:
        messages.success(request, "تم تأكيد الاستلام. حالة الطلب: مكتمل.")
    return redirect("orders:detail", pk=order.pk)

# Payment page (Moyasar form)
@login_required
def pay_view(request, pk):
    refresh_states()
    order = get_object_or_404(Order.objects.select_related("asset"), pk=pk, buyer=request.user)

    # Payable check
    if not order.is_payable:
        messages.error(request, "لا يمكن دفع هذا الطلب. تأكد من حالته ومهلة الدفع.")
        return redirect("orders:detail", pk=order.pk)
    if not settings.MOYASAR_PUBLISHABLE_KEY:
        messages.error(request, "بوابة الدفع غير مهيأة حالياً.")
        return redirect("orders:detail", pk=order.pk)

    # Form settings (all values from the server)
    callback_url = request.build_absolute_uri(
        reverse("orders:payment_callback", args=[order.pk])
    )
    context = {
        "order": order,
        "moyasar_config": {
            "amount": order.amount_halalas,
            "description": order.number,
            "publishable_api_key": settings.MOYASAR_PUBLISHABLE_KEY,
            "callback_url": callback_url,
        },
    }
    return render(request, "orders/pay.html", context)


# Payment callback (Moyasar redirects here with ?id=)
@login_required
def payment_callback_view(request, pk):
    order = get_object_or_404(Order.objects.select_related("asset"), pk=pk, buyer=request.user)

    # Payment id
    moyasar_id = request.GET.get("id", "").strip()
    if not moyasar_id:
        messages.error(request, "لم تصل بيانات عملية الدفع. حاول مرة أخرى.")
        return redirect("orders:detail", pk=order.pk)

    # Verify on the server
    try:
        confirm_payment(order, moyasar_id)
    except ValidationError as error:
        messages.error(request, error.messages[0])
    else:
        messages.success(request, "تم الدفع. حالة الطلب: مدفوع.")

        # Invoice result (set after commit)
        invoice_issued = getattr(order, "invoice_issued", None)
        if invoice_issued is False:
            messages.warning(request, "تعذر إنشاء الفاتورة الآن، يمكنك إعادة المحاولة من صفحة الطلب.")
        elif invoice_issued and not order.invoice_emailed:
            messages.warning(request, "تم الدفع وحفظ الفاتورة، لكن تعذر إرسالها بالإيميل.")
        elif invoice_issued:
            messages.info(request, "تم إرسال الفاتورة إلى بريدك.")

    return redirect("orders:detail", pk=order.pk)