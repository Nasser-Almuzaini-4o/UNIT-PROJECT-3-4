from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import IndividualProfile, InstitutionProfile


class RegisterUserForm(UserCreationForm):
    email = forms.EmailField(label="البريد الإلكتروني")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("هذا البريد مستخدم في حساب آخر.")
        return email


class UserUpdateForm(forms.ModelForm):
    email = forms.EmailField(label="البريد الإلكتروني")

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")
        labels = {"first_name": "الاسم الأول", "last_name": "اسم العائلة"}

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        taken = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if taken.exists():
            raise forms.ValidationError("هذا البريد مستخدم في حساب آخر.")
        return email


class IndividualProfileForm(forms.ModelForm):
    class Meta:
        model = IndividualProfile
        fields = ("phone", "city")
        labels = {"phone": "رقم الجوال", "city": "المدينة"}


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
        help_texts = {"proof_file": "PDF أو صورة، حتى 5 ميجابايت. لا يظهر إلا لفريق التوثيق."}
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "proof_file": forms.FileInput(attrs={"accept": ".pdf,.jpg,.jpeg,.png,.webp"}),
        }

    def clean_cr_number(self):
        return self.cleaned_data["cr_number"].strip()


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