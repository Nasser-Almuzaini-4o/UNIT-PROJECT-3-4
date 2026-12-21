import logging
import smtplib
from pathlib import Path
from django.templatetags.static import static
from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.mail import EmailMultiAlternatives
from django.db import IntegrityError, transaction
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Invoice


logger = logging.getLogger(__name__)

# Invoice settings
FONT_REGULAR = "invoices/fonts/IBMPlexSansArabic-Regular.ttf"
FONT_BOLD = "invoices/fonts/IBMPlexSansArabic-Bold.ttf"
MSG_ISSUE_FAILED = "تعذر إنشاء الفاتورة الآن، يمكنك إعادة المحاولة من صفحة الطلب."


# Invoice number (INV-YYYY-NNNNNN from the order pk)
def build_invoice_number(order):
    year = timezone.localtime(order.paid_at or timezone.now()).year
    return f"INV-{year}-{order.pk:06d}"


# Local font as file URI (WeasyPrint cannot use @import)
def font_uri(static_path):
    path = finders.find(static_path)
    if not path:
        raise ValidationError(MSG_ISSUE_FAILED)
    return Path(path).as_uri()


# Buyer phone from either profile
def buyer_phone(user):
    for name in ("individualprofile", "institutionprofile"):
        profile = getattr(user, name, None)
        if profile is not None and getattr(profile, "phone", ""):
            return profile.phone
    return ""


# PDF bytes from the invoice template
def render_invoice_pdf(invoice):
    from orders.models import Payment
    from weasyprint import HTML

    order = invoice.order
    context = {
        "invoice": invoice,
        "order": order,
        "seller": order.seller,
        "buyer": order.buyer,
        "buyer_phone": buyer_phone(order.buyer),
        "asset": order.asset,
        "payment": order.payment_set.filter(status=Payment.Status.PAID).first(),
        "issued_at": timezone.localtime(invoice.created_at),
        "font_regular": font_uri(FONT_REGULAR),
        "font_bold": font_uri(FONT_BOLD),
    }
    html = render_to_string("invoices/pdf.html", context)
    return HTML(string=html).write_pdf()


# Issue invoice (contract): one per paid order
def issue_invoice(order):
    from orders.models import Order

    # Paid orders only
    if order.status not in (Order.Status.PAID, Order.Status.COMPLETED):
        raise ValidationError("تُصدر الفاتورة بعد الدفع فقط.")

    # One invoice per order
    try:
        with transaction.atomic():
            invoice, _ = Invoice.objects.get_or_create(
                order=order, defaults={"number": build_invoice_number(order)}
            )
    except IntegrityError:
        invoice = Invoice.objects.get(order=order)

    # Already generated
    if invoice.pdf:
        return invoice

    # Generate and save the PDF
    try:
        pdf_bytes = render_invoice_pdf(invoice)
    except (ImportError, OSError, ValueError) as error:
        logger.error("Invoice PDF failed for order %s: %s", order.pk, error)
        raise ValidationError(MSG_ISSUE_FAILED)

    invoice.pdf.save(f"{invoice.number}.pdf", ContentFile(pdf_bytes), save=True)
    return invoice

# ==========================================================
# Email
# ==========================================================

# Invoice recipients (buyer and seller, no duplicates)
def invoice_recipients(invoice):
    order = invoice.order
    emails = [order.buyer.email, order.seller.user.email]
    return list(dict.fromkeys(email for email in emails if email))


# Send invoice (contract): True when sent
def send_invoice(invoice):
    # PDF and recipients
    if not invoice.pdf:
        return False
    recipients = invoice_recipients(invoice)
    if not recipients:
        return False

    # Shared content
    order = invoice.order
    subject = f"فاتورة {invoice.number} | وفرة"
    pickup = order.pickup_info
    logo_url = f"{settings.SITE_URL}{static('main/images/brand/wafrah-logo.png')}" if settings.SITE_URL else ""

    # Send (one message per recipient: emails stay private)
    try:
        with invoice.pdf.open("rb") as pdf_file:
            pdf_bytes = pdf_file.read()

        for recipient in recipients:
            # Content per recipient (pickup info for the buyer only)
            context = {
                "invoice": invoice,
                "order": order,
                "is_buyer": recipient == order.buyer.email,
                "pickup": pickup,
                "logo_url": logo_url,
            }
            text_body = render_to_string("invoices/email/invoice.txt", context)
            html_body = render_to_string("invoices/email/invoice.html", context)

            message = EmailMultiAlternatives(
                subject, text_body, settings.DEFAULT_FROM_EMAIL, [recipient]
            )
            message.attach_alternative(html_body, "text/html")
            message.attach(f"{invoice.number}.pdf", pdf_bytes, "application/pdf")
            message.send()
    except (smtplib.SMTPException, OSError, ValueError) as error:
        logger.error("Invoice email failed for %s: %s", invoice.number, error)
        return False

    # Mark as emailed
    invoice.emailed_at = timezone.now()
    invoice.save(update_fields=["emailed_at"])
    return True


# Issue and send together (used after payment and by the issue page)
def issue_and_send(order):
    try:
        invoice = issue_invoice(order)
    except ValidationError as error:
        logger.error("Invoice not issued for order %s: %s", order.pk, error.messages)
        return None, False
    return invoice, send_invoice(invoice)