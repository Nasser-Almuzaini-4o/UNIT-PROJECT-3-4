from django.db import models

# Create your models here.
from django.conf import settings
from django.core.validators import FileExtensionValidator
from .storage import private_storage
from .validators import validate_max_5mb


class IndividualProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    phone = models.CharField(max_length=20)
    city = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username


class InstitutionProfile(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "بانتظار التوثيق"
        VERIFIED = "verified", "موثقة"
        REJECTED = "rejected", "مرفوضة"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    cr_number = models.CharField(max_length=20, unique=True)
    city = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    description = models.TextField(blank=True)
    proof_file = models.FileField(
        upload_to="proofs/",
        storage=private_storage,
        validators=[
            FileExtensionValidator(["pdf", "jpg", "jpeg", "png", "webp"]),
            validate_max_5mb,
        ],
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    rejection_reason = models.TextField(blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_institutions",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [("verify_institution", "Can verify institutions")]

    def __str__(self):
        return self.name

    @property
    def is_verified(self):
        return self.status == self.Status.VERIFIED
    

class EmailVerification(models.Model):
    """كود تحقق البريد لحساب جديد. الكود محفوظ مشفّراً، ويُحذف بعد الاستخدام."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    sent_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"تحقق بريد: {self.user.username}"