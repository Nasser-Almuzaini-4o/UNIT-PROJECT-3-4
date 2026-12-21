from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max, Sum
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone

from accounts.models import InstitutionProfile
from accounts.services import get_institution
from assets.models import Asset
from assets.services import favorites_count, public_assets
from auctions.models import Auction
from auctions.services import close_expired_auctions
from orders.models import Order
from orders.services import expire_orders

# قيم الحالات حرفياً كما في القسم 5 من المرجع
PENDING_PAYMENT = "pending_payment"
PAID_STATUSES = ("paid", "completed")
LIVE_AUCTION_STATUSES = (Auction.Status.SCHEDULED, Auction.Status.ACTIVE)


def _buyer_section(user):
    """المشتري: الطلبات التي تنتظر الدفع، المزايدات الجارية، وملخص المشتريات."""
    my_orders = Order.objects.filter(buyer=user)
    pending = my_orders.filter(status=PENDING_PAYMENT)
    paid = my_orders.filter(status__in=PAID_STATUSES).aggregate(total=Sum("amount"), count=Count("id"))
    # الفلترة قبل annotate تجعل Max تحسب مزايدات هذا المستخدم فقط
    active_bids = (
        Auction.objects.filter(bid__bidder=user, status__in=Auction.OPEN_STATUSES)
        .annotate(my_bid=Max("bid__amount"))
        .select_related("asset")
        .order_by("ends_at")
    )
    return {
        "pending_orders": pending.select_related("asset").order_by("expires_at")[:5],
        "pending_count": pending.count(),
        "orders_count": my_orders.count(),
        "paid_count": paid["count"],
        "spent_total": paid["total"] or 0,
        "active_bids": active_bids[:5],
        "active_bids_count": active_bids.count(),
        "favorites_count": favorites_count(user),
    }


def _seller_section(institution):
    """المؤسسة الموثقة: قرارات معلقة (أقدم 5)، المبيعات، والأصول حسب الحالة."""
    asset_counts = dict(
        Asset.objects.filter(institution=institution)
        .values_list("status")
        .annotate(n=Count("id"))
        .order_by()
    )
    assets_total = sum(asset_counts.values())
    sales = Order.objects.filter(seller=institution)
    paid = sales.filter(status__in=PAID_STATUSES).aggregate(total=Sum("amount"), count=Count("id"))
    decisions = (
        Auction.objects.filter(asset__institution=institution, status=Auction.Status.AWAITING_DECISION)
        .select_related("asset")
        .order_by("decision_deadline")
    )
    tiles = []
    for value, label in Asset.Status.choices:
        count = asset_counts.get(value, 0)
        tiles.append({
            "value": value,
            "label": label,
            "count": count,
            "percent": round(count * 100 / assets_total) if assets_total else 0,
        })
    return {
        "asset_tiles": tiles,
        "assets_total": assets_total,
        "decisions": decisions[:5],
        "decisions_count": decisions.count(),
        "live_auctions": Auction.objects.filter(
            asset__institution=institution, status__in=LIVE_AUCTION_STATUSES
        ).count(),
        "sales_awaiting_payment": sales.filter(status=PENDING_PAYMENT).count(),
        "sales_paid_count": paid["count"],
        "sales_total": paid["total"] or 0,
        "recent_sales": sales.select_related("asset", "buyer").order_by("-created_at")[:5],
    }


def _staff_section(user):
    """فريق المنصة: كل جزء يظهر حسب صلاحيته. ترجع None لمن ليس له شيء."""
    data = {}
    if user.has_perm("accounts.verify_institution"):
        pending = InstitutionProfile.objects.filter(
            status=InstitutionProfile.Status.PENDING
        ).order_by("created_at")
        data["pending_institutions"] = pending[:5]
        data["pending_institutions_count"] = pending.count()
    if user.is_staff:
        week_ago = timezone.now() - timedelta(days=7)
        users = get_user_model().objects
        orders = Order.objects.all()
        paid = orders.filter(status__in=PAID_STATUSES)
        data["stats"] = {
            "users": users.count(),
            "users_new": users.filter(date_joined__gte=week_ago).count(),
            "institutions": InstitutionProfile.objects.filter(
                status=InstitutionProfile.Status.VERIFIED
            ).count(),
            "institutions_pending": InstitutionProfile.objects.filter(
                status=InstitutionProfile.Status.PENDING
            ).count(),
            "assets": public_assets().count(),
            "auctions": Auction.objects.filter(status=Auction.Status.ACTIVE).count(),
            "auctions_awaiting": Auction.objects.filter(
                status=Auction.Status.AWAITING_DECISION
            ).count(),
            "orders": paid.count(),
            "orders_pending": orders.filter(status=PENDING_PAYMENT).count(),
            "revenue": paid.aggregate(total=Sum("amount"))["total"] or 0,
        }
        data["recent_orders"] = (
            orders.select_related("asset", "buyer", "seller").order_by("-created_at")[:6]
        )
    return data or None


def _role(user, institution, staff):
    """شارة نوع الحساب أعلى اللوحة."""
    if user.is_superuser:
        return {"label": "مدير النظام", "icon": "shield-check", "tone": "primary"}
    if user.is_staff or staff:
        return {"label": "فريق المنصة", "icon": "shield-check", "tone": "primary"}
    if institution is None:
        return {"label": "حساب فرد", "icon": "user", "tone": "neutral"}
    if institution.status == InstitutionProfile.Status.VERIFIED:
        return {"label": "مؤسسة موثّقة", "icon": "badge-check", "tone": "success"}
    if institution.status == InstitutionProfile.Status.REJECTED:
        return {"label": "توثيق مرفوض", "icon": "circle-alert", "tone": "danger"}
    return {"label": "بانتظار التوثيق", "icon": "hourglass", "tone": "warning"}


def _attention(buyer, seller, staff):
    """أشياء تحتاج إجراء الآن، تظهر أعلى اللوحة كروابط سريعة."""
    items = []
    if staff and staff.get("pending_institutions_count"):
        items.append({
            "icon": "building-2", "count": staff["pending_institutions_count"],
            "text": "مؤسسة تنتظر التوثيق", "href": reverse("accounts:verification_list"),
        })
    if seller and seller["decisions_count"]:
        items.append({
            "icon": "gavel", "count": seller["decisions_count"],
            "text": "مزاد ينتظر قرارك", "href": "#seller-decisions",
        })
    if buyer["pending_count"]:
        items.append({
            "icon": "credit-card", "count": buyer["pending_count"],
            "text": "طلب ينتظر الدفع", "href": "#buyer-pending",
        })
    return items


@login_required
def home(request):
    # تحديث الحالات المنتهية قبل العرض حتى لا تظهر حالة قديمة (القسم 11)
    close_expired_auctions()
    expire_orders()

    user = request.user
    institution = get_institution(user)
    is_verified = institution is not None and institution.status == InstitutionProfile.Status.VERIFIED

    buyer = _buyer_section(user)
    seller = _seller_section(institution) if is_verified else None
    staff = _staff_section(user)

    # الفرد يرى المشتريات دائماً، والمؤسسة الموثقة وفريق المنصة فقط إذا كان لهم نشاط شراء
    has_buying = any(
        (buyer["orders_count"], buyer["active_bids_count"], buyer["favorites_count"])
    )
    show_buyer = has_buying or not (staff or seller)
    # روابط التنقل بين الأقسام تظهر فقط إذا كان في الصفحة أكثر من قسم
    sections = [
        (anchor, label, icon)
        for anchor, label, icon, shown in (
            ("staff", "إدارة المنصة", "shield-check", staff),
            ("seller", "مبيعات المؤسسة", "store", seller),
            ("buyer", "مشترياتي", "shopping-bag", show_buyer),
        )
        if shown
    ]

    return render(request, "dashboard/home.html", {
        "buyer": buyer,
        "show_buyer": show_buyer,
        "institution": institution,
        "seller": seller,
        "staff": staff,
        "role": _role(user, institution, staff),
        "attention": _attention(buyer, seller, staff),
        "sections": sections,
    })