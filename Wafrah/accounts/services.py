from .models import InstitutionProfile


def get_institution(user):
    """ترجع بروفايل المؤسسة للمستخدم، أو None إذا لم يكن مؤسسة أو غير مسجل."""
    if not user.is_authenticated:
        return None
    try:
        return user.institutionprofile
    except InstitutionProfile.DoesNotExist:
        return None


def is_verified_institution(user):
    institution = get_institution(user)
    return institution is not None and institution.status == InstitutionProfile.Status.VERIFIED