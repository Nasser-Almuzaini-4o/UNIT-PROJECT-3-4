from django.shortcuts import render
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max, Sum
from accounts.models import InstitutionProfile
from accounts.services import get_institution
from assets.models import Asset
from assets.services import public_assets , favorites_count
from auctions.models import Auction
from auctions.services import close_expired_auctions
from orders.models import Order
from orders.services import expire_orders

# قيم الحالات حرفياً كما في القسم 5 من المرجع
PENDING_PAYMENT = "pending_payment"
PAID_STATUSES = ("paid", "completed")
LIVE_AUCTION_STATUSES = (Auction.Status.SCHEDULED, Auction.Status.ACTIVE)


def _buyer_section(user):
    """المشتري: الطلبات التي تنتظر الدفع، والمزايدات الجارية."""
    my_orders = Order.objects.filter(buyer=user)
    pending = my_orders.filter(status=PENDING_PAYMENT)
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
    sales = Order.objects.filter(seller=institution)
    paid = sales.filter(status__in=PAID_STATUSES).aggregate(total=Sum("amount"), count=Count("id"))
    decisions = (
        Auction.objects.filter(asset__institution=institution, status=Auction.Status.AWAITING_DECISION)
        .select_related("asset")
        .order_by("decision_deadline")
    )
    return {
        "asset_tiles": [
            (value, label, asset_counts.get(value, 0)) for value, label in Asset.Status.choices
        ],
        "assets_total": sum(asset_counts.values()),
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
        paid = Order.objects.filter(status__in=PAID_STATUSES)
        data["stats"] = {
            "users": get_user_model().objects.count(),
            "institutions": InstitutionProfile.objects.filter(
                status=InstitutionProfile.Status.VERIFIED
            ).count(),
            "assets": public_assets().count(),
            "auctions": Auction.objects.filter(status=Auction.Status.ACTIVE).count(),
            "orders": paid.count(),
            "revenue": paid.aggregate(total=Sum("amount"))["total"] or 0,
        }
    return data or None


@login_required
def home(request):
    # تحديث الحالات المنتهية قبل العرض حتى لا تظهر حالة قديمة (القسم 11)
    close_expired_auctions()
    expire_orders()

    user = request.user
    institution = get_institution(user)
    is_verified = institution is not None and institution.status == InstitutionProfile.Status.VERIFIED
    return render(request, "dashboard/home.html", {
        "buyer": _buyer_section(user),
        "institution": institution,
        "seller": _seller_section(institution) if is_verified else None,
        "staff": _staff_section(user),
    })