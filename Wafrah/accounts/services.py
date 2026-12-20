import logging
import secrets
import smtplib
from datetime import timedelta

import cloudinary.uploader
from cloudinary.exceptions import Error as CloudinaryError
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Avatar, EmailVerification, IndividualProfile, InstitutionProfile
logger = logging.getLogger(__name__)

Status = InstitutionProfile.Status


def get_institution(user):
    """ترجع بروفايل المؤسسة للمستخدم، أو None إذا لم يكن مؤسسة أو غير مسجل."""
    if not user.is_authenticated:
        return None
    try:
        return user.institutionprofile
    except InstitutionProfile.DoesNotExist:
        return None


def get_individual(user):
    """ترجع بروفايل الفرد، أو None."""
    if not user.is_authenticated:
        return None
    try:
        return user.individualprofile
    except IndividualProfile.DoesNotExist:
        return None


def is_verified_institution(user):
    institution = get_institution(user)
    return institution is not None and institution.status == Status.VERIFIED


def create_account(user_form, profile_form):
    """ينشئ المستخدم (غير مفعّل حتى تأكيد البريد) وبروفايله معاً في transaction واحدة."""
    with transaction.atomic():
        user = user_form.save(commit=False)
        user.is_active = False
        user.save()
        profile = profile_form.save(commit=False)
        profile.user = user
        profile.save()
    return user


def update_profile(user_form, profile_form=None):
    """يحفظ تعديلات الحساب. المؤسسة المرفوضة تعود إلى pending ويُمسح سبب الرفض.
    ترجع True إذا أُعيد طلب التوثيق للمراجعة."""
    resubmitted = False
    with transaction.atomic():
        user_form.save()
        if profile_form is not None:
            profile = profile_form.save(commit=False)
            if isinstance(profile, InstitutionProfile) and profile.status == Status.REJECTED:
                profile.status = Status.PENDING
                profile.rejection_reason = ""
                resubmitted = True
            profile.save()
    return resubmitted


def approve_institution(institution, staff_user):
    updated = InstitutionProfile.objects.filter(pk=institution.pk, status=Status.PENDING).update(
        status=Status.VERIFIED,
        verified_by=staff_user,
        verified_at=timezone.now(),
        rejection_reason="",
    )
    if not updated:
        raise ValidationError("لا يمكن توثيق إلا طلب بانتظار التوثيق.")


def reject_institution(institution, reason):
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError("اكتب سبب الرفض.")
    updated = InstitutionProfile.objects.filter(pk=institution.pk, status=Status.PENDING).update(
        status=Status.REJECTED,
        rejection_reason=reason,
    )
    if not updated:
        raise ValidationError("لا يمكن رفض إلا طلب بانتظار التوثيق.")


# ---------------------------------------------------------------- تحقق البريد

CODE_TTL = timedelta(minutes=10)
RESEND_AFTER = timedelta(seconds=60)
MAX_ATTEMPTS = 5


def mask_email(email):
    """m***@gmail.com"""
    local, _, domain = (email or "").partition("@")
    if not domain:
        return email
    return f"{local[:1]}***@{domain}"


def send_verification_code(user, new_email=""):
    """ينشئ كوداً جديداً من 6 أرقام (صالح 10 دقائق) ويرسله.
    بدون new_email: تفعيل حساب جديد (يرسل لبريد الحساب).
    مع new_email: تغيير البريد (يرسل للبريد الجديد، والبريد الحالي لا يتغير حتى التأكيد).
    ترجع False إذا فشل الإرسال."""
    code = f"{secrets.randbelow(10**6):06d}"
    now = timezone.now()
    EmailVerification.objects.update_or_create(
        user=user,
        defaults={
            "new_email": new_email,
            "code_hash": make_password(code),
            "expires_at": now + CODE_TTL,
            "attempts": 0,
            "sent_at": now,
        },
    )
    context = {
        "user": user,
        "code": code,
        "minutes": int(CODE_TTL.total_seconds() // 60),
        "is_change": bool(new_email),
    }
    subject = "كود تأكيد بريدك الجديد في وفرة" if new_email else "كود تأكيد بريدك في وفرة"
    try:
        send_mail(
            subject=f"{subject}: {code}",
            message=render_to_string("accounts/email/verification_code.txt", context),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[new_email or user.email],
            html_message=render_to_string("accounts/email/verification_code.html", context),
        )
    except (smtplib.SMTPException, OSError, ValueError):
        logger.exception("Verification email failed for user %s", user.pk)
        return False
    return True


def can_resend_code(user):
    """True إذا مرّت 60 ثانية على آخر إرسال (أو لا يوجد كود)."""
    record = EmailVerification.objects.filter(user=user).first()
    return record is None or timezone.now() - record.sent_at >= RESEND_AFTER


def pending_email_change(user):
    """طلب تغيير البريد القائم (لم تنتهِ صلاحيته)، أو None."""
    return (
        EmailVerification.objects.filter(user=user, expires_at__gt=timezone.now())
        .exclude(new_email="")
        .first()
    )


def _check_code(record, code):
    """يتحقق من الكود مقابل السجل. عند الخطأ يزيد المحاولات ويرمي ValidationError."""
    code = (code or "").strip()
    if len(code) != 6 or not code.isdigit():
        raise ValidationError("أدخل الكود المكوّن من 6 أرقام.")
    if record is None or record.expires_at <= timezone.now():
        raise ValidationError("انتهت صلاحية الكود. اطلب كوداً جديداً.")
    if record.attempts >= MAX_ATTEMPTS:
        raise ValidationError("تجاوزت عدد المحاولات. اطلب كوداً جديداً.")

    if not check_password(code, record.code_hash):
        updated = EmailVerification.objects.filter(
            pk=record.pk, attempts__lt=MAX_ATTEMPTS
        ).update(attempts=F("attempts") + 1)
        remaining = MAX_ATTEMPTS - (record.attempts + 1)
        if not updated or remaining <= 0:
            raise ValidationError("تجاوزت عدد المحاولات. اطلب كوداً جديداً.")
        raise ValidationError(f"الكود غير صحيح. المحاولات المتبقية: {remaining}.")


def verify_email_code(user, code):
    """تفعيل حساب جديد. عند النجاح يفعّل الحساب ويحذف الكود."""
    record = EmailVerification.objects.filter(user=user, new_email="").first()
    _check_code(record, code)
    with transaction.atomic():
        user.is_active = True
        user.save(update_fields=["is_active"])
        record.delete()


def confirm_email_change(user, code):
    """تأكيد البريد الجديد. عند النجاح يغيّر البريد ويحذف الكود."""
    record = EmailVerification.objects.filter(user=user).exclude(new_email="").first()
    _check_code(record, code)
    new_email = record.new_email
    # قد يكون شخص آخر سجّل بنفس البريد أثناء انتظار الكود
    if get_user_model().objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():
        record.delete()
        raise ValidationError("هذا البريد أصبح مستخدماً في حساب آخر. اختر بريداً مختلفاً.")
    with transaction.atomic():
        user.email = new_email
        user.save(update_fields=["email"])
        record.delete()
    return new_email


def cancel_email_change(user):
    """يحذف طلب تغيير البريد. ترجع True إذا كان فيه طلب."""
    deleted, _ = EmailVerification.objects.filter(user=user).exclude(new_email="").delete()
    return bool(deleted)



# ---------------------------------------------------------------- صورة الحساب

AVATAR_SIZES = {"sm": 38, "md": 56, "lg": 96}


def get_avatar(user):
    """صورة الحساب أو None."""
    if not getattr(user, "is_authenticated", False):
        return None
    try:
        return user.avatar
    except Avatar.DoesNotExist:
        return None


def avatar_url(user, size="md"):
    """رابط الصورة مقصوصة مربعة بحجم مناسب (ضعف الحجم للشاشات الدقيقة)، أو "" بدون صورة."""
    avatar = get_avatar(user)
    if avatar is None or not avatar.image:
        return ""
    px = AVATAR_SIZES.get(size, AVATAR_SIZES["md"]) * 2
    return avatar.image.build_url(
        secure=True, width=px, height=px, crop="fill", gravity="auto",
        fetch_format="auto", quality="auto",
    )


def avatar_initial(user):
    """الحرف الأول للعرض بدون صورة: اسم المؤسسة، أو الاسم الأول، أو اسم المستخدم."""
    if not getattr(user, "is_authenticated", False):
        return "؟"
    institution = get_institution(user)
    name = (institution.name if institution else "") or user.first_name or user.username
    return name.strip()[:1].upper() or "؟"


def _destroy_cloudinary(public_id):
    if not public_id:
        return
    try:
        cloudinary.uploader.destroy(public_id, invalidate=True)
    except (CloudinaryError, OSError):
        logger.warning("Could not delete old avatar %s", public_id)


def set_avatar(user, file):
    """يرفع صورة جديدة ويحذف القديمة من Cloudinary. يرمي CloudinaryError لو فشل الرفع."""
    avatar = get_avatar(user)
    old_public_id = avatar.image.public_id if avatar and avatar.image else None
    if avatar is None:
        avatar = Avatar(user=user)
    avatar.image = file
    avatar.save()
    _destroy_cloudinary(old_public_id)
    return avatar


def remove_avatar(user):
    avatar = get_avatar(user)
    if avatar is None:
        return False
    public_id = avatar.image.public_id if avatar.image else None
    avatar.delete()
    _destroy_cloudinary(public_id)
    return True