from datetime import timedelta
from decimal import Decimal

from django import forms
from django.utils import timezone

from .models import Auction


# Date-time input settings
DATETIME_FORMAT = "%Y-%m-%dT%H:%M"
START_TOLERANCE = timedelta(minutes=1)


# Date-time widget
def datetime_widget():
    return forms.DateTimeInput(attrs={"type": "datetime-local"}, format=DATETIME_FORMAT)


# Create auction form
class AuctionForm(forms.ModelForm):

    # Fields and widgets
    class Meta:
        model = Auction
        fields = ["start_price", "reserve_price", "min_increment", "starts_at", "ends_at"]
        widgets = {
            "start_price": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
            "reserve_price": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
            "min_increment": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
            "starts_at": datetime_widget(),
            "ends_at": datetime_widget(),
        }
        help_texts = {
            "start_price": "أول مزايدة لا تقل عن هذا السعر.",
            "reserve_price": "لا يظهر للمشترين. إذا لم يصل له أعلى عرض، تقرر أنت القبول أو الرفض.",
            "min_increment": "الفرق الأدنى بين كل مزايدة والتي قبلها.",
            "ends_at": "عند هذا الوقت يُغلق المزاد تلقائياً.",
        }

    # Accepted date-time formats
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("starts_at", "ends_at"):
            self.fields[name].input_formats = [DATETIME_FORMAT]

    # Auction rules (4.3)
    def clean(self):
        cleaned = super().clean()
        start_price = cleaned.get("start_price")
        reserve_price = cleaned.get("reserve_price")
        starts_at = cleaned.get("starts_at")
        ends_at = cleaned.get("ends_at")

        # Start time
        if starts_at and starts_at < timezone.now() - START_TOLERANCE:
            self.add_error("starts_at", "وقت البداية لا يمكن أن يكون في الماضي.")

        # End time
        if starts_at and ends_at and ends_at <= starts_at:
            self.add_error("ends_at", "وقت النهاية يجب أن يكون بعد وقت البداية.")

        # Reserve price
        if start_price and reserve_price and reserve_price < start_price:
            self.add_error("reserve_price", "الحد الأدنى المقبول يجب ألا يقل عن سعر البداية.")

        return cleaned


# Bid form
class BidForm(forms.Form):

    # Amount field
    amount = forms.DecimalField(
        label="مبلغ المزايدة (ريال)",
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
        widget=forms.NumberInput(attrs={"step": "0.01", "inputmode": "decimal"}),
    )

    # Minimum hint from the auction
    def __init__(self, *args, auction=None, **kwargs):
        super().__init__(*args, **kwargs)
        if auction is not None:
            minimum = auction.next_min_bid
            self.fields["amount"].widget.attrs["min"] = str(minimum)
            self.fields["amount"].widget.attrs["placeholder"] = f"{minimum:,.0f} أو أكثر"