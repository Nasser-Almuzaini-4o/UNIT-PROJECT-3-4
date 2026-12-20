from django import template

from accounts.services import avatar_initial, avatar_url

register = template.Library()


@register.inclusion_tag("accounts/partials/avatar.html")
def user_avatar(user, size="sm"):
    """دائرة صورة الحساب: الصورة إن وُجدت، وإلا الحرف الأول.
    الاستخدام: {% load avatars %}{% user_avatar request.user %} أو size="md" / "lg"."""
    return {
        "url": avatar_url(user, size),
        "initial": avatar_initial(user),
        "size": size,
        "shape": "avatar",
    }


@register.inclusion_tag("accounts/partials/avatar.html")
def institution_logo(institution, size="md"):
    """شعار المؤسسة = صورة حساب صاحبها، وإلا أول حرف من اسمها."""
    return {
        "url": avatar_url(institution.user, size),
        "initial": (institution.name.strip()[:1] or "؟"),
        "size": size,
        "shape": "institution-logo",
    }