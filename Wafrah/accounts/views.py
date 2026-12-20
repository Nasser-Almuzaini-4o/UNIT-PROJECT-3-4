import os

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from cloudinary.exceptions import Error as CloudinaryError
from assets.services import public_assets, with_list_price

from . import services
from .forms import (
    IndividualProfileForm,
    InstitutionProfileForm,
    InstitutionRegisterUserForm,
    InstitutionUserUpdateForm,
    RegisterUserForm,
    UserUpdateForm,
    VerificationDecisionForm,
    VerifyCodeForm,
    AvatarForm
)
from .models import EmailVerification, InstitutionProfile

Status = InstitutionProfile.Status
FORM_ERROR = "تعذر الحفظ. راجع الحقول المحددة."
VERIFY_SESSION_KEY = "verify_user_id"
SEND_FAILED = "تعذر إرسال كود التحقق الآن، اضغط إعادة الإرسال."


def _start_verification(request, user):
    """يحفظ الحساب في الجلسة ويرسل الكود. ترجع True إذا نجح الإرسال."""
    request.session[VERIFY_SESSION_KEY] = user.pk
    return services.send_verification_code(user)


def _pending_user(request):
    """الحساب المنتظر للتحقق من الجلسة، أو None."""
    user_id = request.session.get(VERIFY_SESSION_KEY)
    if not user_id:
        return None
    return get_user_model().objects.filter(pk=user_id, is_active=False).first()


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
            if _start_verification(request, user):
                messages.success(request, "تم إنشاء حسابك. أرسلنا كود تحقق إلى بريدك.")
            else:
                messages.warning(request, SEND_FAILED)
            return redirect("accounts:verify_email")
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
        user_form = InstitutionRegisterUserForm(request.POST)
        profile_form = InstitutionProfileForm(request.POST, request.FILES)
        if user_form.is_valid() and profile_form.is_valid():
            user = services.create_account(user_form, profile_form)
            if _start_verification(request, user):
                messages.success(request, "تم إنشاء حسابك. أرسلنا كود تحقق إلى بريدك.")
            else:
                messages.warning(request, SEND_FAILED)
            return redirect("accounts:verify_email")
        messages.error(request, FORM_ERROR)
    else:
        user_form = InstitutionRegisterUserForm()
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

        # حساب لم يؤكد بريده: كلمة المرور صحيحة ولديه سجل تحقق ← نرسله لصفحة الكود.
        # شرط السجل يمنع تفعيل حساب عطّله الأدمن عن طريق هذه الصفحة.
        pending = _unverified_user(request.POST.get("username", ""), request.POST.get("password", ""))
        if pending:
            request.session[VERIFY_SESSION_KEY] = pending.pk
            if not services.can_resend_code(pending):
                messages.info(request, "حسابك غير مفعّل. أدخل الكود الذي أرسلناه إلى بريدك.")
            elif services.send_verification_code(pending):
                messages.info(request, "حسابك غير مفعّل. أرسلنا كود تحقق إلى بريدك.")
            else:
                messages.warning(request, SEND_FAILED)
            return redirect("accounts:verify_email")

        messages.error(request, "اسم المستخدم أو كلمة المرور غير صحيحة.")
    return render(request, "accounts/login.html", {"form": form, "next": next_url})


def _unverified_user(username, password):
    """الحساب غير المفعّل الذي ينتظر تحقق البريد، إذا كانت كلمة مروره صحيحة."""
    user = get_user_model().objects.filter(username=username, is_active=False).first()
    if not (user and user.check_password(password)):
        return None
    if EmailVerification.objects.filter(user=user, new_email="").exists():
        return user
    return None


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "تم تسجيل الخروج.")
    return redirect("main:home")


# ---------------------------------------------------------------- تحقق البريد

def verify_email(request):
    user = _pending_user(request)
    if user is None:
        request.session.pop(VERIFY_SESSION_KEY, None)
        return redirect("accounts:login")

    form = VerifyCodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.verify_email_code(user, form.cleaned_data["code"])
        except ValidationError as error:
            form.add_error("code", error.messages[0])
        else:
            request.session.pop(VERIFY_SESSION_KEY, None)
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, "تم تأكيد بريدك وتفعيل حسابك.")
            return redirect("accounts:profile")

    return render(request, "accounts/verify_email.html", {
        "form": form,
        "masked_email": services.mask_email(user.email),
        "resend_url": reverse("accounts:resend_code"),
    })


@require_POST
def resend_code(request):
    user = _pending_user(request)
    if user is None:
        return redirect("accounts:login")
    if not services.can_resend_code(user):
        messages.warning(request, "انتظر دقيقة قبل طلب كود جديد.")
    elif services.send_verification_code(user):
        messages.success(request, "أرسلنا كوداً جديداً إلى بريدك.")
    else:
        messages.warning(request, SEND_FAILED)
    return redirect("accounts:verify_email")


@login_required
def verify_email_change(request):
    pending = services.pending_email_change(request.user)
    if pending is None:
        if services.cancel_email_change(request.user):  # كان فيه طلب وانتهت صلاحيته
            messages.warning(request, "انتهت صلاحية الكود وبقي بريدك كما هو. أدخل البريد الجديد مرة أخرى.")
            return redirect("accounts:profile_edit")
        messages.info(request, "لا يوجد طلب تغيير بريد قائم.")
        return redirect("accounts:profile")

    form = VerifyCodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.confirm_email_change(request.user, form.cleaned_data["code"])
        except ValidationError as error:
            if services.pending_email_change(request.user) is None:
                messages.error(request, error.messages[0])
                return redirect("accounts:profile_edit")
            form.add_error("code", error.messages[0])
        else:
            messages.success(request, "تم تأكيد بريدك الجديد وتحديثه.")
            return redirect("accounts:profile")

    return render(request, "accounts/verify_email.html", {
        "form": form,
        "masked_email": services.mask_email(pending.new_email),
        "is_change": True,
        "resend_url": reverse("accounts:resend_email_change"),
        "cancel_url": reverse("accounts:cancel_email_change"),
    })


@login_required
@require_POST
def resend_email_change(request):
    pending = services.pending_email_change(request.user)
    if pending is None:
        messages.info(request, "انتهى طلب تغيير البريد. أدخل البريد الجديد مرة أخرى.")
        return redirect("accounts:profile_edit")
    if not services.can_resend_code(request.user):
        messages.warning(request, "انتظر دقيقة قبل طلب كود جديد.")
    elif services.send_verification_code(request.user, pending.new_email):
        messages.success(request, "أرسلنا كوداً جديداً إلى بريدك الجديد.")
    else:
        messages.warning(request, SEND_FAILED)
    return redirect("accounts:verify_email_change")


@login_required
@require_POST
def cancel_email_change(request):
    services.cancel_email_change(request.user)
    messages.info(request, "أُلغي تغيير البريد، وبقي بريدك الحالي كما هو.")
    return redirect("accounts:profile")


# ---------------------------------------------------------------- الملف الشخصي

@login_required
def profile(request):
    pending_count = None
    if request.user.has_perm("accounts.verify_institution"):
        pending_count = InstitutionProfile.objects.filter(status=Status.PENDING).count()
    return render(request, "accounts/profile.html", {
        "institution": services.get_institution(request.user),
        "individual": services.get_individual(request.user),
        "pending_count": pending_count,
        "pending_email": services.pending_email_change(request.user),
    })

@login_required
def profile_edit(request):
    institution = services.get_institution(request.user)
    individual = services.get_individual(request.user)
    UserForm = InstitutionUserUpdateForm if institution else UserUpdateForm
    current_email = request.user.email  # قبل أن يغيّره الفورم على الكائن

    def build_profile_form(data=None, files=None):
        if institution:
            return InstitutionProfileForm(data, files, instance=institution)
        if individual:
            return IndividualProfileForm(data, instance=individual)
        return None  # مثل superuser بدون بروفايل

    if request.method == "POST":
        user_form = UserForm(request.POST, instance=request.user)
        profile_form = build_profile_form(request.POST, request.FILES)
        avatar_form = AvatarForm(request.POST, request.FILES)
        forms_valid = (
            user_form.is_valid()
            and (profile_form is None or profile_form.is_valid())
            and avatar_form.is_valid()
        )
        if forms_valid:
            new_email = user_form.cleaned_data["email"]
            email_changed = new_email.lower() != (current_email or "").lower()
            # البريد لا يتغير هنا أبداً: يتغير فقط بعد تأكيد الكود
            user_form.instance.email = current_email
            resubmitted = services.update_profile(user_form, profile_form)
            _save_avatar(request, avatar_form)

            if email_changed:
                if not services.can_resend_code(request.user):
                    messages.warning(request, "حفظنا بقية التعديلات. انتظر دقيقة قبل طلب كود جديد للبريد.")
                elif services.send_verification_code(request.user, new_email):
                    messages.info(
                        request,
                        "حفظنا بقية التعديلات. أرسلنا كوداً إلى بريدك الجديد، "
                        "ولن يتغير بريدك حتى تؤكده.",
                    )
                else:
                    messages.warning(request, SEND_FAILED)
                return redirect("accounts:verify_email_change")

            if resubmitted:
                messages.success(request, "تم حفظ التعديلات. أُعيد طلب التوثيق للمراجعة.")
            else:
                messages.success(request, "تم حفظ التعديلات.")
            return redirect("accounts:profile")
        # الفورم يعرض ما كتبه المستخدم، ونرجع بيانات الحساب في الصفحة كما هي محفوظة
        request.user.refresh_from_db(fields=["first_name", "last_name", "email"])
        messages.error(request, FORM_ERROR)
    else:
        user_form = UserForm(instance=request.user)
        profile_form = build_profile_form()
        avatar_form = AvatarForm()

    return render(request, "accounts/profile_edit.html", {
        "user_form": user_form,
        "profile_form": profile_form,
        "avatar_form": avatar_form,
        "has_avatar": services.get_avatar(request.user) is not None,
        "institution": institution,
    })


def _save_avatar(request, avatar_form):
    """يرفع الصورة الجديدة أو يزيل الحالية. فشل الرفع ما يلغي باقي التعديلات."""
    photo = avatar_form.cleaned_data.get("photo")
    try:
        if photo:
            services.set_avatar(request.user, photo)
        elif avatar_form.cleaned_data.get("remove_photo"):
            services.remove_avatar(request.user)
    except (CloudinaryError, OSError):
        messages.warning(request, "حفظنا بقية التعديلات، لكن تعذر رفع الصورة الآن. حاول مرة أخرى.")


        
# ---------------------------------------------------------------- المؤسسات

def institution_list(request):
    q = request.GET.get("q", "").strip()
    city = request.GET.get("city", "").strip()

    verified = InstitutionProfile.objects.filter(status=Status.VERIFIED)
    institutions = verified.select_related("user__avatar")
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
    institution = get_object_or_404(InstitutionProfile.objects.select_related("user__avatar"), pk=pk)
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