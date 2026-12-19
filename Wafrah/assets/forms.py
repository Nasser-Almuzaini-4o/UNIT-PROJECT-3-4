from django import forms
from django.core.validators import FileExtensionValidator

from accounts.validators import validate_max_5mb

from .models import Asset


class AssetForm(forms.ModelForm):
    class Meta:
        model = Asset
        fields = (
            "title",
            "category",
            "description",
            "quantity",
            "condition",
            "depreciation_percent",
            "city",
            "sale_type",
            "direct_price",
        )
        labels = {
            "title": "اسم الأصل",
            "category": "التصنيف",
            "description": "الوصف",
            "quantity": "الكمية",
            "condition": "الحالة",
            "depreciation_percent": "نسبة الإهلاك (%)",
            "city": "المدينة",
            "sale_type": "طريقة البيع",
            "direct_price": "السعر (ريال)",
        }
        help_texts = {
            "quantity": "تُباع الكمية كاملة في عملية واحدة.",
            "depreciation_percent": "من 0 إلى 100.",
            "direct_price": "للبيع المباشر فقط. في المزاد تحدد الأسعار عند إنشاء المزاد.",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "sale_type": forms.RadioSelect,
            "quantity": forms.NumberInput(attrs={"min": 1}),
            "depreciation_percent": forms.NumberInput(attrs={"min": 0, "max": 100}),
            "direct_price": forms.NumberInput(attrs={"min": "0.01", "step": "0.01"}),
        }

    def __init__(self, *args, lock_sale_type=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].empty_label = "اختر التصنيف"
        self.fields["sale_type"].choices = Asset.SaleType.choices  # بدون خيار فارغ في أزرار الاختيار
        if lock_sale_type:
            self.fields["sale_type"].disabled = True
            self.fields["sale_type"].help_text = "لا تتغير طريقة البيع بعد نشر الأصل."

    def clean(self):
        data = super().clean()
        if data.get("sale_type") == Asset.SaleType.AUCTION:
            data["direct_price"] = None  # المزاد بدون سعر ثابت
        return data


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    """حقل صور متعددة: يتحقق من كل صورة (صورة حقيقية، jpg/png/webp، حتى 5MB)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault(
            "widget", MultipleFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"})
        )
        kwargs.setdefault(
            "validators",
            [FileExtensionValidator(["jpg", "jpeg", "png", "webp"]), validate_max_5mb],
        )
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        items = data if isinstance(data, (list, tuple)) else [data]
        files = [super(MultipleImageField, self).clean(item, initial) for item in items if item]
        if self.required and not files:
            raise forms.ValidationError(self.error_messages["required"], code="required")
        return files


class AssetImagesForm(forms.Form):
    images = MultipleImageField(
        label="الصور",
        required=False,
        help_text="JPG أو PNG أو WebP، حتى 5 ميجابايت للصورة. صورة واحدة على الأقل للنشر.",
    )