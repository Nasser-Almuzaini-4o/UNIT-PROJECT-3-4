
import os

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from assets.services import public_assets, with_list_price
from . import services
from .forms import (
    IndividualProfileForm,
    InstitutionProfileForm,
    RegisterUserForm,
    UserUpdateForm,
    VerificationDecisionForm,
)
from .models import InstitutionProfile

Status = InstitutionProfile.Status
FORM_ERROR = "تعذر الحفظ. راجع الحقول المحددة."


# ---------------------------------------------------------------- التسجيل والدخول

def register_choice(request):
    if request.user.is_authenticated:
        return redirect("main:home")
    return render(request, "accounts/register_choice.html")


def register_individual(request):
    if request.user.is_authenticated:
        return redirect("main:home")
    if request.method == "POST":
        user_form = RegisterUserForm(request.POST)
        profile_form = IndividualProfileForm(request.POST)
        if user_form.is_valid() and profile_form.is_valid():
            user = services.create_account(user_form, profile_form)
            login(request, user)
            messages.success(request, "تم إنشاء حسابك بنجاح.")
            return redirect("main:home")
        messages.error(request, FORM_ERROR)
    else:
        user_form = RegisterUserForm()
        profile_form = IndividualProfileForm()
    return render(request, "accounts/register_individual.html", {
        "user_form": user_form,
        "profile_form": profile_form,
    })


def register_institution(request):
    if request.user.is_authenticated:
        return redirect("main:home")
    if request.method == "POST":
        user_form = RegisterUserForm(request.POST)
        profile_form = InstitutionProfileForm(request.POST, request.FILES)
        if user_form.is_valid() and profile_form.is_valid():
            user = services.create_account(user_form, profile_form)
            login(request, user)
            messages.success(request, "تم التسجيل. حسابك بانتظار التوثيق.")
            return redirect("accounts:profile")
        messages.error(request, FORM_ERROR)
    else:
        user_form = RegisterUserForm()
        profile_form = InstitutionProfileForm()
    return render(request, "accounts/register_institution.html", {
        "user_form": user_form,
        "profile_form": profile_form,
    })


def login_view(request):
    if request.user.is_authenticated:
        return redirect("main:home")
    next_url = request.POST.get("next") or request.GET.get("next", "")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            login(request, form.get_user())
            safe = url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            )
            return redirect(next_url if next_url and safe else "main:home")
        messages.error(request, "اسم المستخدم أو كلمة المرور غير صحيحة.")
    return render(request, "accounts/login.html", {"form": form, "next": next_url})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "تم تسجيل الخروج.")
    return redirect("main:home")


# ---------------------------------------------------------------- الملف الشخصي

@login_required
def profile(request):
    return render(request, "accounts/profile.html", {
        "institution": services.get_institution(request.user),
        "individual": services.get_individual(request.user),
    })


@login_required
def profile_edit(request):
    institution = services.get_institution(request.user)
    individual = services.get_individual(request.user)

    def build_profile_form(data=None, files=None):
        if institution:
            return InstitutionProfileForm(data, files, instance=institution)
        if individual:
            return IndividualProfileForm(data, instance=individual)
        return None  # مثل superuser بدون بروفايل

    if request.method == "POST":
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = build_profile_form(request.POST, request.FILES)
        if user_form.is_valid() and (profile_form is None or profile_form.is_valid()):
            resubmitted = services.update_profile(user_form, profile_form)
            if resubmitted:
                messages.success(request, "تم حفظ التعديلات. أُعيد طلب التوثيق للمراجعة.")
            else:
                messages.success(request, "تم حفظ التعديلات.")
            return redirect("accounts:profile")
        messages.error(request, FORM_ERROR)
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = build_profile_form()

    return render(request, "accounts/profile_edit.html", {
        "user_form": user_form,
        "profile_form": profile_form,
        "institution": institution,
    })


# ---------------------------------------------------------------- المؤسسات

def institution_list(request):
    q = request.GET.get("q", "").strip()
    city = request.GET.get("city", "").strip()

    verified = InstitutionProfile.objects.filter(status=Status.VERIFIED)
    institutions = verified
    if q:
        institutions = institutions.filter(name__icontains=q)
    if city:
        institutions = institutions.filter(city=city)
    institutions = institutions.annotate(
        available_count=Count("asset", filter=Q(asset__status="available"))
    ).order_by("name")

    page_obj = Paginator(institutions, 12).get_page(request.GET.get("page"))
    cities = verified.order_by("city").values_list("city", flat=True).distinct()
    return render(request, "accounts/institution_list.html", {
        "page_obj": page_obj,
        "q": q,
        "city": city,
        "cities": cities,
    })


def institution_detail(request, pk):
    institution = get_object_or_404(InstitutionProfile, pk=pk)
    if institution.status != Status.VERIFIED:
        is_owner = request.user.is_authenticated and institution.user_id == request.user.id
        if not (is_owner or request.user.has_perm("accounts.verify_institution")):
            raise Http404
    assets = (
        with_list_price(public_assets().filter(institution=institution))
        .select_related("category", "institution")
        .prefetch_related("assetimage_set")
        .order_by("-created_at")[:12]
    )
    return render(request, "accounts/institution_detail.html", {
        "institution": institution,
        "assets": assets,
    })


# ---------------------------------------------------------------- التوثيق

@login_required
@permission_required("accounts.verify_institution", raise_exception=True)
def verification_list(request):
    status = request.GET.get("status", Status.PENDING)
    if status not in Status.values:
        status = Status.PENDING
    institutions = (
        InstitutionProfile.objects.filter(status=status)
        .select_related("user")
        .order_by("created_at")
    )
    counts = dict(
        InstitutionProfile.objects.values_list("status").annotate(n=Count("id")).order_by()
    )
    tabs = [(value, label, counts.get(value, 0)) for value, label in Status.choices]
    page_obj = Paginator(institutions, 12).get_page(request.GET.get("page"))
    return render(request, "accounts/verification_list.html", {
        "page_obj": page_obj,
        "status": status,
        "tabs": tabs,
    })


@login_required
@permission_required("accounts.verify_institution", raise_exception=True)
def verification_review(request, pk):
    institution = get_object_or_404(InstitutionProfile.objects.select_related("user"), pk=pk)
    form = VerificationDecisionForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            try:
                if form.cleaned_data["decision"] == "approve":
                    services.approve_institution(institution, request.user)
                    messages.success(request, "تم توثيق المؤسسة.")
                else:
                    services.reject_institution(institution, form.cleaned_data["reason"])
                    messages.success(request, "تم رفض الطلب.")
                return redirect("accounts:verification_list")
            except ValidationError as error:
                messages.error(request, error.messages[0])
                return redirect("accounts:verification_review", pk=pk)
        messages.error(request, FORM_ERROR)
    return render(request, "accounts/verification_review.html", {
        "institution": institution,
        "form": form,
    })


@login_required
def proof_file(request, pk):
    """يعرض ملف الإثبات الخاص لصاحب المؤسسة ولمن لديه صلاحية التوثيق فقط."""
    institution = get_object_or_404(InstitutionProfile, pk=pk)
    allowed = institution.user_id == request.user.id or request.user.has_perm(
        "accounts.verify_institution"
    )
    if not allowed or not institution.proof_file:
        raise Http404
    try:
        handle = institution.proof_file.open("rb")
    except FileNotFoundError:
        raise Http404
    return FileResponse(handle, filename=os.path.basename(institution.proof_file.name))