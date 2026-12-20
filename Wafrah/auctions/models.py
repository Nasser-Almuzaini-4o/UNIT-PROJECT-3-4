from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


# Shared amount settings
AMOUNT_OPTIONS = {"max_digits": 12, "decimal_places": 2}
MIN_AMOUNT = [MinValueValidator(Decimal("0.01"))]


# Auction
class Auction(models.Model):

    # Status values
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "مجدول"
        ACTIVE = "active", "جارٍ"
        AWAITING_DECISION = "awaiting_decision", "بانتظار قرار البائع"
        AWARDED = "awarded", "رسا على مشترٍ"
        NO_BIDS = "no_bids", "بدون مزايدات"
        REJECTED = "rejected", "رُفض العرض"
        CANCELLED = "cancelled", "ملغى"

    # Open statuses (block a new auction for the same asset)
    OPEN_STATUSES = (Status.SCHEDULED, Status.ACTIVE, Status.AWAITING_DECISION)

    # Relations
    asset = models.ForeignKey(
        "assets.Asset", on_delete=models.PROTECT, verbose_name="الأصل"
    )

    # Prices
    start_price = models.DecimalField("سعر البداية", validators=MIN_AMOUNT, **AMOUNT_OPTIONS)
    reserve_price = models.DecimalField("الحد الأدنى المقبول", validators=MIN_AMOUNT, **AMOUNT_OPTIONS)
    min_increment = models.DecimalField(
        "أقل زيادة", default=Decimal("500"), validators=MIN_AMOUNT, **AMOUNT_OPTIONS
    )
    current_amount = models.DecimalField(
        "أعلى مزايدة", null=True, blank=True, **AMOUNT_OPTIONS
    )

    # Timing
    starts_at = models.DateTimeField("وقت البداية")
    ends_at = models.DateTimeField("وقت النهاية")
    decision_deadline = models.DateTimeField("مهلة قرار البائع", null=True, blank=True)

    # State
    status = models.CharField(
        "الحالة", max_length=20, choices=Status.choices, default=Status.SCHEDULED
    )
    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True)

    # Meta
    class Meta:
        ordering = ["-created_at"]
        verbose_name = "مزاد"
        verbose_name_plural = "المزادات"
        permissions = [
            ("cancel_auction", "Can cancel auctions"),
        ]

    def __str__(self):
        return f"{self.asset} ({self.get_status_display()})"

    # Open check
    @property
    def is_open(self):
        return self.status in self.OPEN_STATUSES

    # Accepting bids now
    @property
    def is_running(self):
        now = timezone.now()
        return self.status == self.Status.ACTIVE and self.starts_at <= now < self.ends_at

    # Lowest acceptable next bid
    @property
    def next_min_bid(self):
        if self.current_amount is None:
            return self.start_price
        return self.current_amount + self.min_increment

    # Quick bid options (one and two increments above the minimum)
    @property
    def quick_bids(self):
        base = self.next_min_bid
        step = self.min_increment
        return [base + step, base + step * 2]


# Bid
class Bid(models.Model):

    # Relations
    auction = models.ForeignKey(Auction, on_delete=models.PROTECT, verbose_name="المزاد")
    bidder = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, verbose_name="المزايد"
    )

    # Values
    amount = models.DecimalField("المبلغ", validators=MIN_AMOUNT, **AMOUNT_OPTIONS)
    created_at = models.DateTimeField("وقت المزايدة", auto_now_add=True)

    # Meta
    class Meta:
        ordering = ["-amount", "-created_at"]
        verbose_name = "مزايدة"
        verbose_name_plural = "المزايدات"

    def __str__(self):
        return f"{self.amount} — {self.auction_id}"