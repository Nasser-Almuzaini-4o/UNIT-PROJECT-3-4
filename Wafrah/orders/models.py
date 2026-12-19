from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


# Shared amount settings
AMOUNT_OPTIONS = {"max_digits": 12, "decimal_places": 2}
MIN_AMOUNT = [MinValueValidator(Decimal("0.01"))]


# Order
class Order(models.Model):

    # Status values
    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", "بانتظار الدفع"
        PAID = "paid", "مدفوع"
        COMPLETED = "completed", "مكتمل"
        EXPIRED = "expired", "انتهت المهلة"
        CANCELLED = "cancelled", "ملغى"

    # Source values
    class Source(models.TextChoices):
        DIRECT = "direct", "بيع مباشر"
        AUCTION = "auction", "مزاد"

    # Active statuses (one per asset)
    ACTIVE_STATUSES = (Status.PENDING_PAYMENT, Status.PAID, Status.COMPLETED)

    # Number (generated from pk after save)
    number = models.CharField(
        "رقم الطلب", max_length=20, unique=True, null=True, blank=True, editable=False
    )

    # Relations
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, verbose_name="المشتري"
    )
    seller = models.ForeignKey(
        "accounts.InstitutionProfile", on_delete=models.PROTECT, verbose_name="البائع"
    )
    asset = models.ForeignKey("assets.Asset", on_delete=models.PROTECT, verbose_name="الأصل")
    auction = models.ForeignKey(
        "auctions.Auction", on_delete=models.PROTECT, null=True, blank=True, verbose_name="المزاد"
    )

    # Values
    amount = models.DecimalField("المبلغ", validators=MIN_AMOUNT, **AMOUNT_OPTIONS)
    source = models.CharField("المصدر", max_length=10, choices=Source.choices)
    status = models.CharField(
        "الحالة", max_length=20, choices=Status.choices, default=Status.PENDING_PAYMENT
    )

    # Timing
    expires_at = models.DateTimeField("مهلة الدفع")
    paid_at = models.DateTimeField("وقت الدفع", null=True, blank=True)
    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True)

    # Meta
    class Meta:
        ordering = ["-created_at"]
        verbose_name = "طلب"
        verbose_name_plural = "الطلبات"
        constraints = [
            models.UniqueConstraint(
                fields=["asset"],
                condition=Q(status__in=["pending_payment", "paid", "completed"]),
                name="one_active_order_per_asset",
            ),
        ]

    def __str__(self):
        return self.number or f"طلب {self.pk}"

    # Waiting for payment and still in time
    @property
    def is_payable(self):
        return self.status == self.Status.PENDING_PAYMENT and self.expires_at > timezone.now()
        # Pickup info (location and contact)
    @property
    def pickup_info(self):
        asset = self.asset
        name = getattr(asset, "pickup_contact_name", "")
        phone = getattr(asset, "pickup_contact_phone", "")
        return {
            "location_url": getattr(asset, "pickup_location_url", ""),
            "contact_name": name,
            "contact_phone": phone,
            "has_contact": bool(name and phone),
        }
    # Amount in halalas (Moyasar)
    @property
    def amount_halalas(self):
        return int((Decimal(self.amount) * 100).to_integral_value())


# Payment
class Payment(models.Model):

    # Status values
    class Status(models.TextChoices):
        PAID = "paid", "ناجحة"
        FAILED = "failed", "فاشلة"
        NEEDS_REFUND = "needs_refund", "تحتاج استرجاع"

    # Relations
    order = models.ForeignKey(Order, on_delete=models.PROTECT, verbose_name="الطلب")

    # Values
    moyasar_id = models.CharField("معرّف عملية ميسر", max_length=64, unique=True)
    amount = models.DecimalField("المبلغ", **AMOUNT_OPTIONS)
    status = models.CharField("الحالة", max_length=20, choices=Status.choices)
    created_at = models.DateTimeField("تاريخ العملية", auto_now_add=True)

    # Meta
    class Meta:
        ordering = ["-created_at"]
        verbose_name = "دفعة"
        verbose_name_plural = "الدفعات"

    def __str__(self):
        return self.moyasar_id