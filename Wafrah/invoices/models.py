from django.db import models

from accounts.storage import private_storage


# Invoice
class Invoice(models.Model):

    # Relations
    order = models.OneToOneField(
        "orders.Order", on_delete=models.PROTECT, verbose_name="الطلب"
    )

    # Number (INV-YYYY-NNNNNN from the order pk)
    number = models.CharField(
        "رقم الفاتورة", max_length=20, unique=True, null=True, blank=True, editable=False
    )

    # Private PDF (private/invoices/, not served publicly)
    pdf = models.FileField(
        "ملف الفاتورة", upload_to="invoices/", storage=private_storage, blank=True
    )

    # Email and timing
    emailed_at = models.DateTimeField("وقت الإرسال بالإيميل", null=True, blank=True)
    created_at = models.DateTimeField("تاريخ الإصدار", auto_now_add=True)

    # Meta
    class Meta:
        ordering = ["-created_at"]
        verbose_name = "فاتورة"
        verbose_name_plural = "الفواتير"

    def __str__(self):
        return self.number or f"فاتورة الطلب {self.order_id}"