from decimal import Decimal

from cloudinary.models import CloudinaryField
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.conf import settings
from accounts.models import InstitutionProfile

from .validators import validate_google_maps_url


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Asset(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "مسودة"
        AVAILABLE = "available", "معروض"
        RESERVED = "reserved", "محجوز"
        SOLD = "sold", "مباع"
        ARCHIVED = "archived", "مؤرشف"

    class SaleType(models.TextChoices):
        AUCTION = "auction", "مزاد"
        DIRECT = "direct", "بيع مباشر"

    class Condition(models.TextChoices):
        NEW = "new", "جديد"
        LIKE_NEW = "like_new", "شبه جديد"
        GOOD = "good", "جيد"
        FAIR = "fair", "مقبول"
        NEEDS_REPAIR = "needs_repair", "يحتاج صيانة"

    institution = models.ForeignKey(InstitutionProfile, on_delete=models.PROTECT)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    title = models.CharField(max_length=200)
    description = models.TextField()
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    condition = models.CharField(max_length=20, choices=Condition.choices)
    depreciation_percent = models.PositiveSmallIntegerField(
        default=0, validators=[MaxValueValidator(100)]
    )
    city = models.CharField(max_length=100)
    sale_type = models.CharField(max_length=10, choices=SaleType.choices)
    direct_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    # الاستلام: يظهر للمشتري في صفحة الطلب بعد الدفع فقط (لا يُعرض في صفحة الأصل العامة)
    pickup_location_url = models.URLField(
        max_length=500, blank=True, validators=[validate_google_maps_url]
    )
    pickup_contact_name = models.CharField(max_length=100, blank=True)
    pickup_contact_phone = models.CharField(max_length=15, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [("moderate_asset", "Can moderate assets")]

    def __str__(self):
        return self.title

    def clean(self):
        if self.sale_type == self.SaleType.DIRECT and not self.direct_price:
            raise ValidationError({"direct_price": "السعر إجباري وأكبر من صفر في البيع المباشر."})
        if self.sale_type == self.SaleType.AUCTION and self.direct_price is not None:
            raise ValidationError({"direct_price": "اترك السعر فارغاً عند البيع بالمزاد."})


class AssetImage(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE)
    image = CloudinaryField("image", folder="wafrah/assets")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.asset} #{self.order}"



class Favorite(models.Model):
    """أصل في مفضلة مستخدم. مرة واحدة لكل مستخدم وأصل."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites"
    )
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "asset"], name="unique_favorite_per_user"),
        ]

    def __str__(self):
        return f"{self.user} ♥ {self.asset}"