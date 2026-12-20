from django import forms
from django.core.validators import FileExtensionValidator
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import IndividualProfile, InstitutionProfile
from .validators import (
    normalize_cr_number,
    normalize_phone,
    phone_variants,
    validate_cr_number,
    validate_max_5mb,
)
PHONE_WIDGET = forms.TextInput(attrs={
    "inputmode": "tel",
    "placeholder": "05XXXXXXXX",
    "dir": "ltr",
    "autocomplete": "tel",
})


def clean_unique_phone(form):
    """يوحّد الجوال ويتأكد أنه غير مستخدم في أي حساب (فرد أو مؤسسة)."""
    phone = normalize_phone(form.cleaned_data["phone"])
    variants = phone_variants(phone)
    me = form.instance.pk
    individuals = IndividualProfile.objects.filter(phone__in=variants)
    institutions = InstitutionProfile.objects.filter(phone__in=variants)
    if isinstance(form.instance, IndividualProfile):
        individuals = individuals.exclude(pk=me)
    else:
        institutions = institutions.exclude(pk=me)
    if individuals.exists() or institutions.exists():
        raise forms.ValidationError("رقم الجوال مسجّل مسبقاً في حساب آخر.")
    return phone


class RegisterUserForm(UserCreationForm):
    first_name = forms.CharField(label="الاسم الأول", max_length=150)
    last_name = forms.CharField(label="اسم العائلة", max_length=150)
    email = forms.EmailField(label="البريد الإلكتروني")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("هذا البريد مستخدم في حساب آخر.")
        return email


class InstitutionRegisterUserForm(RegisterUserForm):
    """حساب المؤسسة بدون اسم شخصي: اسم المؤسسة في بروفايلها."""

    first_name = None
    last_name = None

    class Meta(RegisterUserForm.Meta):
        fields = ("username", "email")


class UserUpdateForm(forms.ModelForm):
    first_name = forms.CharField(label="الاسم الأول", max_length=150)
    last_name = forms.CharField(label="اسم العائلة", max_length=150)
    email = forms.EmailField(label="البريد الإلكتروني")

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        taken = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if taken.exists():
            raise forms.ValidationError("هذا البريد مستخدم في حساب آخر.")
        return email


class InstitutionUserUpdateForm(UserUpdateForm):
    first_name = None
    last_name = None

    class Meta(UserUpdateForm.Meta):
        fields = ("email",)


class IndividualProfileForm(forms.ModelForm):
    class Meta:
        model = IndividualProfile
        fields = ("phone", "city")
        labels = {"phone": "رقم الجوال", "city": "المدينة"}
        widgets = {"phone": PHONE_WIDGET}

    def clean_phone(self):
        return clean_unique_phone(self)


class InstitutionProfileForm(forms.ModelForm):
    class Meta:
        model = InstitutionProfile
        fields = ("name", "cr_number", "city", "phone", "description", "proof_file")
        labels = {
            "name": "اسم المؤسسة",
            "cr_number": "رقم السجل التجاري",
            "city": "المدينة",
            "phone": "رقم الجوال",
            "description": "نبذة عن المؤسسة",
            "proof_file": "ملف الإثبات",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "proof_file": forms.FileInput(attrs={"accept": ".pdf,.jpg,.jpeg,.png,.webp"}),
            "cr_number": forms.TextInput(attrs={
                "inputmode": "numeric",
                "maxlength": "10",
                "placeholder": "70XXXXXXXX",
                "dir": "ltr",
            }),
            "phone": PHONE_WIDGET,
        }
        help_texts = {
            "proof_file": "PDF أو صورة، حتى 5 ميجابايت. لا يظهر إلا لفريق التوثيق.",
            "cr_number": "10 أرقام ويبدأ بـ 70.",
        }

    def clean_cr_number(self):
        cr_number = normalize_cr_number(self.cleaned_data["cr_number"])
        validate_cr_number(cr_number)
        taken = InstitutionProfile.objects.filter(cr_number=cr_number).exclude(pk=self.instance.pk)
        if taken.exists():
            raise forms.ValidationError("رقم السجل التجاري مسجّل مسبقاً في حساب آخر.")
        return cr_number

    def clean_phone(self):
        return clean_unique_phone(self)


class VerificationDecisionForm(forms.Form):
    decision = forms.ChoiceField(choices=[("approve", "قبول"), ("reject", "رفض")])
    reason = forms.CharField(
        label="سبب الرفض",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    def clean(self):
        data = super().clean()
        if data.get("decision") == "reject" and not (data.get("reason") or "").strip():
            self.add_error("reason", "اكتب سبب الرفض.")
        return data


class VerifyCodeForm(forms.Form):
    code = forms.CharField(
        label="كود التحقق",
        max_length=6,
        widget=forms.TextInput(attrs={
            "inputmode": "numeric",
            "autocomplete": "one-time-code",
            "maxlength": "6",
            "pattern": "[0-9]{6}",
            "placeholder": "000000",
            "class": "form-control code-input notranslate",
            "translate": "no",
            "autofocus": True,
        }),
    )



class AvatarForm(forms.Form):
    """صورة الحساب: رفع صورة جديدة أو إزالة الحالية. الاثنين اختياريين."""

    photo = forms.ImageField(
        label="صورة الحساب",
        required=False,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"]), validate_max_5mb],
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        help_text="اختيارية. JPG أو PNG أو WebP حتى 5 ميجابايت. الأفضل صورة مربعة.",
    )
    remove_photo = forms.BooleanField(label="إزالة الصورة الحالية", required=False)

    def clean(self):
        data = super().clean()
        if data.get("photo") and data.get("remove_photo"):
            data["remove_photo"] = False  # صورة جديدة تكفي، ما نحذف ونرفع بنفس الوقت
        return data