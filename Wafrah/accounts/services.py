from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import IndividualProfile, InstitutionProfile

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
    """ينشئ المستخدم وبروفايله (فرد أو مؤسسة) معاً في transaction واحدة."""
    with transaction.atomic():
        user = user_form.save()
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