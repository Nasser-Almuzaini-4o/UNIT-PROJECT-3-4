from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from .services import get_institution, is_verified_institution


def verified_institution_required(view_func):
    """يسمح فقط للمؤسسة الموثقة، ويحوّل غيرها إلى صفحة الحساب مع رسالة."""

    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not is_verified_institution(request.user):
            if get_institution(request.user) is None:
                messages.error(request, "هذه الصفحة للمؤسسات الموثقة فقط.")
            else:
                messages.warning(request, "حسابك بانتظار التوثيق، لا يمكنك البيع قبل توثيقه.")
            return redirect("accounts:profile")
        return view_func(request, *args, **kwargs)

    return wrapper