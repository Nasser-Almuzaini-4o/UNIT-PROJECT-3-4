from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Max, Prefetch, Q
from django.db.models.functions import Coalesce
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import verified_institution_required
from accounts.services import get_institution
from assets.models import Asset, AssetImage, Category

from .forms import AuctionForm, BidForm
from .models import Auction
from .services import (
    cancel_auction,
    check_can_create,
    close_expired_auctions,
    create_auction,
    decide,
    get_top_bid,
    place_bid,
)


# List settings
PER_PAGE = 12
ENDING_SOON = timedelta(hours=24)
PUBLIC_STATUSES = (Auction.Status.SCHEDULED, Auction.Status.ACTIVE)
SORT_FIELDS = {
    "ending": "ends_at",
    "newest": "-created_at",
    "price_asc": "price",
    "price_desc": "-price",
}
SORT_OPTIONS = [
    ("ending", "ينتهي قريباً"),
    ("newest", "الأحدث"),
    ("price_asc", "السعر: الأقل"),
    ("price_desc", "السعر: الأعلى"),
]


# Base queryset (asset, institution, category, ordered images)
def auction_queryset():
    images = Prefetch("asset__assetimage_set", queryset=AssetImage.objects.order_by("order", "pk"))
    return Auction.objects.select_related(
        "asset__institution", "asset__category"
    ).prefetch_related(images)


# Ending-soon flag for cards
def mark_ending_soon(auctions):
    now = timezone.now()
    for auction in auctions:
        auction.ending_soon = (
            auction.status == Auction.Status.ACTIVE and auction.ends_at - now <= ENDING_SOON
        )


# Auctions list
def auction_list_view(request):
    close_expired_auctions()

    # Filters
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    status = request.GET.get("status", "").strip()
    sort = request.GET.get("sort", "ending")
    if sort not in SORT_FIELDS:
        sort = "ending"

    # Query
    auctions = (
        auction_queryset()
        .filter(status__in=PUBLIC_STATUSES)
        .annotate(price=Coalesce("current_amount", "start_price"), bids_count=Count("bid"))
    )
    if q:
        auctions = auctions.filter(
            Q(asset__title__icontains=q) | Q(asset__institution__name__icontains=q)
        )
    if category:
        auctions = auctions.filter(asset__category__slug=category)
    if status in PUBLIC_STATUSES:
        auctions = auctions.filter(status=status)
    auctions = auctions.order_by(SORT_FIELDS[sort], "pk")

    # Pagination
    page_obj = Paginator(auctions, PER_PAGE).get_page(request.GET.get("page"))
    mark_ending_soon(page_obj.object_list)
    params = request.GET.copy()
    params.pop("page", None)

    # Render
    context = {
        "page_obj": page_obj,
        "categories": Category.objects.order_by("name"),
        "filters": {"q": q, "category": category, "status": status, "sort": sort},
        "sort_options": SORT_OPTIONS,
        "has_filters": bool(q or category or status),
        "querystring": params.urlencode(),
    }
    return render(request, "auctions/list.html", context)


# Detail context (shared by detail and failed bid)
def build_detail_context(request, auction, bid_form):
    user = request.user
    now = timezone.now()

    # Roles
    institution = get_institution(user)
    is_owner = institution is not None and institution.pk == auction.asset.institution_id
    can_cancel_any = user.has_perm("auctions.cancel_auction")

    # Bids (hidden names)
    bids_count = auction.bid_set.count()
    numbers = {}
    for bidder_id in auction.bid_set.order_by("created_at").values_list("bidder_id", flat=True):
        numbers.setdefault(bidder_id, len(numbers) + 1)

    bids = list(auction.bid_set.order_by("-amount", "-created_at")[:20])
    for bid in bids:
        bid.is_mine = bid.bidder_id == user.id
        bid.label = "أنت" if bid.is_mine else f"مزايد {numbers[bid.bidder_id]}"

    # Countdown target
    countdown_target = None
    if auction.is_running:
        countdown_target = auction.ends_at
    elif auction.status == Auction.Status.SCHEDULED and auction.starts_at > now:
        countdown_target = auction.starts_at

    return {
        "auction": auction,
        "images": auction.asset.assetimage_set.all(),
        "bids": bids,
        "bids_count": bids_count,
        "bid_form": bid_form,
        "is_owner": is_owner,
        "is_leading": bool(bids) and bids[0].is_mine,
        "can_bid": user.is_authenticated and not is_owner and auction.is_running,
        "can_decide": is_owner and auction.status == Auction.Status.AWAITING_DECISION,
        "can_cancel": auction.is_open and ((is_owner and bids_count == 0) or can_cancel_any),
        "countdown_target": countdown_target,
    }


# Auction detail
def auction_detail_view(request, pk):
    close_expired_auctions()
    auction = get_object_or_404(auction_queryset(), pk=pk)
    context = build_detail_context(request, auction, BidForm(auction=auction))
    return render(request, "auctions/detail.html", context)


# Place bid (POST only)
@login_required
@require_POST
def bid_view(request, pk):
    auction = get_object_or_404(auction_queryset(), pk=pk)
    form = BidForm(request.POST, auction=auction)

    # Valid amount
    if form.is_valid():
        try:
            place_bid(auction, request.user, form.cleaned_data["amount"])
        except ValidationError as error:
            messages.error(request, error.messages[0])
        else:
            messages.success(request, "تم تسجيل مزايدتك. أنت صاحب أعلى عرض الآن.")
            return redirect("auctions:detail", pk=auction.pk)
    else:
        messages.error(request, "تعذر الحفظ. راجع الحقول المحددة.")

    # Failed: same page, input kept
    context = build_detail_context(request, auction, form)
    return render(request, "auctions/detail.html", context)



# Asset page (falls back to auctions list until assets pages exist)
def asset_page_url(asset):
    try:
        return reverse("assets:detail", args=[asset.pk])
    except NoReverseMatch:
        return reverse("auctions:list")


# Create auction (verified owner)
@verified_institution_required
def create_view(request, asset_id):
    asset = get_object_or_404(
        Asset.objects.select_related("category"), pk=asset_id, institution__user=request.user
    )

    # Asset eligibility
    try:
        check_can_create(asset)
    except ValidationError as error:
        messages.error(request, error.messages[0])
        return redirect(asset_page_url(asset))

    # Submit
    form = AuctionForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            try:
                auction = create_auction(asset, **form.cleaned_data)
            except ValidationError as error:
                messages.error(request, error.messages[0])
            else:
                messages.success(request, "تم إنشاء المزاد ونشر الأصل.")
                return redirect("auctions:detail", pk=auction.pk)
        else:
            messages.error(request, "تعذر الحفظ. راجع الحقول المحددة.")

    # Render
    context = {
        "form": form,
        "asset": asset,
        "has_image": asset.assetimage_set.exists(),
        "asset_url": asset_page_url(asset),
    }
    return render(request, "auctions/create.html", context)


# Seller decision (owner, awaiting decision)
@verified_institution_required
def decision_view(request, pk):
    close_expired_auctions()
    auction = get_object_or_404(
        Auction.objects.select_related("asset"), pk=pk, asset__institution__user=request.user
    )

    # State check
    if auction.status != Auction.Status.AWAITING_DECISION:
        messages.info(request, "هذا المزاد لا ينتظر قراراً.")
        return redirect("auctions:detail", pk=auction.pk)

    # Submit
    if request.method == "POST":
        choice = request.POST.get("decision")
        if choice not in ("accept", "reject"):
            messages.error(request, "اختر قبول العرض أو رفضه.")
            return redirect("auctions:decision", pk=auction.pk)

        accept = choice == "accept"
        try:
            decide(auction, accept)
        except ValidationError as error:
            messages.error(request, error.messages[0])
        else:
            if accept:
                messages.success(
                    request,
                    "تم قبول العرض. حالة المزاد: رسا على المشتري، وحالة الطلب: بانتظار الدفع.",
                )
            else:
                messages.success(request, "تم رفض العرض. أُعيد الأصل إلى المسودة.")
        return redirect("auctions:detail", pk=auction.pk)

    # Render
    top_bid = get_top_bid(auction)
    context = {
        "auction": auction,
        "top_bid": top_bid,
        "gap": auction.reserve_price - top_bid.amount if top_bid else None,
    }
    return render(request, "auctions/decision.html", context)


# Cancel auction (owner without bids, or cancel_auction permission)
@login_required
def cancel_view(request, pk):
    auction = get_object_or_404(Auction.objects.select_related("asset__institution"), pk=pk)

    # Access: owner or permission holder, otherwise not found
    institution = get_institution(request.user)
    is_owner = institution is not None and institution.pk == auction.asset.institution_id
    if not is_owner and not request.user.has_perm("auctions.cancel_auction"):
        raise Http404

    # Submit
    if request.method == "POST":
        try:
            cancel_auction(auction, request.user)
        except ValidationError as error:
            messages.error(request, error.messages[0])
        else:
            messages.success(request, "تم إلغاء المزاد وأُعيد الأصل إلى المسودة.")
        return redirect("auctions:detail", pk=auction.pk)

    # Pre-check on GET
    bids_count = auction.bid_set.count()
    if not auction.is_open:
        messages.error(request, "لا يمكن إلغاء هذا المزاد.")
        return redirect("auctions:detail", pk=auction.pk)
    if bids_count and not request.user.has_perm("auctions.cancel_auction"):
        messages.error(request, "لا يمكن إلغاء مزاد عليه مزايدات.")
        return redirect("auctions:detail", pk=auction.pk)

    # Confirm page
    return render(request, "auctions/cancel.html", {"auction": auction, "bids_count": bids_count})


# My bids: tabs and result labels
MY_BIDS_TABS = {
    "open": Auction.OPEN_STATUSES,
    "closed": (
        Auction.Status.AWARDED,
        Auction.Status.REJECTED,
        Auction.Status.CANCELLED,
        Auction.Status.NO_BIDS,
    ),
}


# Bidder's result for one auction
def bid_result(auction):
    is_top = auction.my_max == auction.current_amount
    status = auction.status

    if status == Auction.Status.ACTIVE:
        return ("أنت صاحب أعلى عرض", "badge-success") if is_top else ("تم تجاوز مزايدتك", "badge-warning")
    if status == Auction.Status.SCHEDULED:
        return ("لم يبدأ", "badge-info")
    if status == Auction.Status.AWAITING_DECISION:
        return ("بانتظار قرار البائع", "badge-warning") if is_top else ("تم تجاوز مزايدتك", "badge-warning")
    if status == Auction.Status.AWARDED:
        return ("فزت بالمزاد", "badge-success") if is_top else ("لم تفز", "badge")
    if status == Auction.Status.REJECTED:
        return ("رُفض العرض", "badge-error") if is_top else ("لم تفز", "badge")
    return ("أُلغي المزاد", "badge-error")


# My bids
@login_required
def my_bids_view(request):
    close_expired_auctions()

    # Tab
    tab = request.GET.get("tab", "open")
    if tab not in MY_BIDS_TABS:
        tab = "open"

    # Auctions I bid on, with my highest bid
    auctions = (
        Auction.objects.filter(bid__bidder=request.user, status__in=MY_BIDS_TABS[tab])
        .select_related("asset")
        .annotate(my_max=Max("bid__amount", filter=Q(bid__bidder=request.user)))
        .distinct()
        .order_by("ends_at" if tab == "open" else "-ends_at")
    )

    # Pagination and results
    page_obj = Paginator(auctions, PER_PAGE).get_page(request.GET.get("page"))
    won_any = False
    for auction in page_obj.object_list:
        auction.result_label, auction.result_class = bid_result(auction)
        auction.is_winner = auction.status == Auction.Status.AWARDED and auction.my_max == auction.current_amount
        won_any = won_any or auction.is_winner

    # Render
    context = {
        "page_obj": page_obj,
        "tab": tab,
        "won_any": won_any,
    }
    return render(request, "auctions/my_bids.html", context)