import logging
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Auction, Bid


logger = logging.getLogger(__name__)

# Business settings
DECISION_WINDOW = timedelta(hours=48)
START_TOLERANCE = timedelta(minutes=1)
RUNNING_STATUSES = (Auction.Status.SCHEDULED, Auction.Status.ACTIVE)


# Amount display (1,500 or 1,500.50)
def format_amount(value):
    if value == value.to_integral_value():
        return f"{value:,.0f}"
    return f"{value:,.2f}"


# Highest bid
def get_top_bid(auction):
    return auction.bid_set.order_by("-amount", "created_at").first()


# Conditional status change (only one process wins)
def _claim(auction, from_statuses, **changes):
    updated = Auction.objects.filter(
        pk=auction.pk, status__in=from_statuses
    ).update(**changes)

    if updated:
        for field, value in changes.items():
            setattr(auction, field, value)
    return bool(updated)


# Activate started auctions
def activate_started_auctions():
    now = timezone.now()
    return Auction.objects.filter(
        status=Auction.Status.SCHEDULED,
        starts_at__lte=now,
        ends_at__gt=now,
    ).update(status=Auction.Status.ACTIVE)

# Asset eligibility for a new auction
def check_can_create(asset):
    from assets.models import Asset

    if asset.sale_type != Asset.SaleType.AUCTION:
        raise ValidationError("طريقة بيع هذا الأصل ليست مزاداً.")
    if asset.status != Asset.Status.DRAFT:
        raise ValidationError("يمكن إنشاء مزاد لأصل في حالة مسودة فقط.")
    if Auction.objects.filter(asset=asset, status__in=Auction.OPEN_STATUSES).exists():
        raise ValidationError("لهذا الأصل مزاد مفتوح بالفعل.")

    
# Create auction
def create_auction(asset, *, start_price, reserve_price, min_increment, starts_at, ends_at):
    from assets.models import Asset
    from assets.models import Asset
    from assets.services import publish_asset

    now = timezone.now()

    # Asset rules
    check_can_create(asset)

    # Auction rules
    if starts_at < now - START_TOLERANCE:
        raise ValidationError("وقت البداية لا يمكن أن يكون في الماضي.")
    if ends_at <= starts_at:
        raise ValidationError("وقت النهاية يجب أن يكون بعد وقت البداية.")
    if reserve_price < start_price:
        raise ValidationError("الحد الأدنى المقبول يجب ألا يقل عن سعر البداية.")
    if min_increment <= 0:
        raise ValidationError("أقل زيادة يجب أن تكون أكبر من صفر.")

    # Save and publish (publish_asset checks the image)
    status = Auction.Status.ACTIVE if starts_at <= now else Auction.Status.SCHEDULED
    with transaction.atomic():
        auction = Auction.objects.create(
            asset=asset,
            start_price=start_price,
            reserve_price=reserve_price,
            min_increment=min_increment,
            starts_at=starts_at,
            ends_at=ends_at,
            status=status,
        )
        publish_asset(asset)
    return auction


# Place bid (contract)
def place_bid(auction, bidder, amount):
    from accounts.services import get_institution

    # Fresh state
    activate_started_auctions()
    auction.refresh_from_db()
    now = timezone.now()

    # Owner can't bid
    institution = get_institution(bidder)
    if institution is not None and institution.pk == auction.asset.institution_id:
        raise ValidationError("لا يمكنك المزايدة على أصل مؤسستك.")

    # Timing
    if now < auction.starts_at:
        raise ValidationError("المزاد لم يبدأ بعد.")
    if auction.status != Auction.Status.ACTIVE or now >= auction.ends_at:
        raise ValidationError("انتهى المزاد ولا يقبل مزايدات.")

    # Minimum amount
    minimum = auction.next_min_bid
    if amount < minimum:
        raise ValidationError(f"المزايدة يجب ألا تقل عن {format_amount(minimum)} ريال.")

    # Save (conditional update on current_amount)
    with transaction.atomic():
        updated = Auction.objects.filter(
            pk=auction.pk,
            status=Auction.Status.ACTIVE,
            ends_at__gt=now,
            current_amount=auction.current_amount,
        ).update(current_amount=amount)

        if updated == 0:
            raise ValidationError("سبقك مزايد آخر بمبلغ أعلى. حدّث الصفحة وحاول مرة أخرى.")

        bid = Bid.objects.create(auction=auction, bidder=bidder, amount=amount)

    auction.current_amount = amount
    return bid


# Award: reserve asset and create order
def _award(auction, bid):
    from assets.services import reserve_asset
    from orders.models import Order
    from orders.services import create_order

    if not reserve_asset(auction.asset):
        raise ValidationError("عذراً، الأصل لم يعد متاحاً.")

    return create_order(
        bid.bidder, auction.asset, bid.amount, Order.Source.AUCTION, auction=auction
    )


# Reject: back to draft
def _reject(auction):
    from assets.models import Asset
    from assets.services import release_asset

    with transaction.atomic():
        claimed = _claim(auction, (Auction.Status.AWAITING_DECISION,), status=Auction.Status.REJECTED)
        if claimed:
            release_asset(auction.asset, Asset.Status.DRAFT)
    return claimed


# Close one ended auction (4.3: a, b, c)
def _close_auction(auction, now):
    from assets.models import Asset
    from assets.services import release_asset

    with transaction.atomic():
        top_bid = get_top_bid(auction)

        # a) No bids
        if top_bid is None:
            if _claim(auction, RUNNING_STATUSES, status=Auction.Status.NO_BIDS):
                release_asset(auction.asset, Asset.Status.DRAFT)

        # b) Reserve met: auto award
        elif top_bid.amount >= auction.reserve_price:
            if _claim(auction, RUNNING_STATUSES, status=Auction.Status.AWARDED):
                _award(auction, top_bid)

        # c) Reserve not met: seller decides
        else:
            _claim(
                auction,
                RUNNING_STATUSES,
                status=Auction.Status.AWAITING_DECISION,
                decision_deadline=now + DECISION_WINDOW,
            )


# Close expired auctions (contract)
def close_expired_auctions():
    now = timezone.now()
    activate_started_auctions()
    closed = 0

    # Ended auctions
    ended = Auction.objects.filter(
        status__in=RUNNING_STATUSES, ends_at__lte=now
    ).select_related("asset")

    for auction in ended:
        try:
            _close_auction(auction, now)
            closed += 1
        except ValidationError as error:
            logger.warning("Auction %s not closed: %s", auction.pk, error.messages)

    # Expired seller decisions (treated as rejection)
    expired_decisions = Auction.objects.filter(
        status=Auction.Status.AWAITING_DECISION, decision_deadline__lte=now
    ).select_related("asset")

    for auction in expired_decisions:
        if _reject(auction):
            closed += 1

    return closed


# Seller decision (contract)
def decide(auction, accept):
    # State check
    if auction.status != Auction.Status.AWAITING_DECISION:
        raise ValidationError("هذا المزاد لا ينتظر قراراً.")

    # Deadline passed
    if auction.decision_deadline and auction.decision_deadline <= timezone.now():
        _reject(auction)
        raise ValidationError("انتهت مهلة القرار وعُدّ العرض مرفوضاً.")

    # Reject
    if not accept:
        if not _reject(auction):
            raise ValidationError("تم اتخاذ القرار مسبقاً.")
        return auction

    # Accept
    with transaction.atomic():
        if not _claim(auction, (Auction.Status.AWAITING_DECISION,), status=Auction.Status.AWARDED):
            raise ValidationError("تم اتخاذ القرار مسبقاً.")
        _award(auction, get_top_bid(auction))
    return auction


# Cancel auction
def cancel_auction(auction, user):
    from assets.models import Asset
    from assets.services import release_asset

    # Rules
    if not auction.is_open:
        raise ValidationError("لا يمكن إلغاء هذا المزاد.")
    if auction.bid_set.exists() and not user.has_perm("auctions.cancel_auction"):
        raise ValidationError("لا يمكن إلغاء مزاد عليه مزايدات.")

    # Cancel and release
    with transaction.atomic():
        if not _claim(auction, Auction.OPEN_STATUSES, status=Auction.Status.CANCELLED):
            raise ValidationError("تغيّرت حالة المزاد، حدّث الصفحة.")
        release_asset(auction.asset, Asset.Status.DRAFT)
    return auction