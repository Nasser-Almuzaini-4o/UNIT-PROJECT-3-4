from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from orders.models import Order, Payment

from .models import Invoice
from .services import MSG_ISSUE_FAILED, issue_and_send

# Invoice for buyer or seller only (others get 404)
def get_user_invoice(request, pk):
    user = request.user
    return get_object_or_404(
        Invoice.objects.select_related(
            "order__asset", "order__buyer", "order__seller__user"
        ),
        Q(order__buyer=user) | Q(order__seller__user=user),
        pk=pk,
    )


# Invoice detail
@login_required
def invoice_detail_view(request, pk):
    invoice = get_user_invoice(request, pk)
    order = invoice.order
    context = {
        "invoice": invoice,
        "order": order,
        "payment": order.payment_set.filter(status=Payment.Status.PAID).first(),
        "is_buyer": order.buyer_id == request.user.id,
    }
    return render(request, "invoices/detail.html", context)


# Protected PDF download (?inline=1 opens in the browser)
@login_required
def invoice_download_view(request, pk):
    invoice = get_user_invoice(request, pk)
    if not invoice.pdf:
        raise Http404

    try:
        pdf_file = invoice.pdf.open("rb")
    except OSError:
        raise Http404

    response = FileResponse(
        pdf_file,
        as_attachment=request.GET.get("inline") != "1",
        filename=f"{invoice.number}.pdf",
        content_type="application/pdf",
    )
    response["Cache-Control"] = "private, no-store"
    return response

# Issue or resend invoice (buyer or seller, POST only)
@login_required
@require_POST
def issue_view(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related("asset", "buyer", "seller__user"),
        Q(buyer=request.user) | Q(seller__user=request.user),
        pk=order_id,
    )

    # Paid orders only
    if order.status not in (Order.Status.PAID, Order.Status.COMPLETED):
        messages.error(request, "تُصدر الفاتورة بعد الدفع فقط.")
        return redirect("orders:detail", pk=order.pk)

    # Issue and send
    invoice, sent = issue_and_send(order)
    if invoice is None:
        messages.error(request, MSG_ISSUE_FAILED)
    elif sent:
        messages.success(request, "تم إرسال الفاتورة إلى بريدك.")
    else:
        messages.warning(request, "تم حفظ الفاتورة، لكن تعذر إرسالها بالإيميل.")

    return redirect("orders:detail", pk=order.pk)