from django.contrib import admin

from django.utils import timezone

from .models import Avatar, EmailVerification, IndividualProfile, InstitutionProfile
@admin.register(IndividualProfile)
class IndividualProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "city", "created_at")
    search_fields = ("user__username", "user__email", "phone", "city")


@admin.register(InstitutionProfile)
class InstitutionProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "cr_number", "city", "status", "created_at")
    search_fields = ("name", "cr_number")
    list_filter = ("status", "city")
    readonly_fields = ("verified_by", "verified_at", "created_at")
    actions = ["verify_selected"]

    @admin.action(description="توثيق المؤسسات المحددة", permissions=["verify"])
    def verify_selected(self, request, queryset):
        count = queryset.exclude(status=InstitutionProfile.Status.VERIFIED).update(
            status=InstitutionProfile.Status.VERIFIED,
            verified_by=request.user,
            verified_at=timezone.now(),
            rejection_reason="",
        )
        self.message_user(request, f"تم توثيق {count} مؤسسة.")

    def has_verify_permission(self, request):
        return request.user.has_perm("accounts.verify_institution")



@admin.register(EmailVerification)
class EmailVerificationAdmin(admin.ModelAdmin):
    """للمتابعة فقط: الكود المشفّر لا يُعرض، وexpires_at قابل للتعديل لاختبار الانتهاء."""

    list_display = ("user", "new_email", "sent_at", "expires_at", "attempts")
    search_fields = ("user__username", "user__email", "new_email")
    fields = ("user", "new_email", "sent_at", "expires_at", "attempts", "created_at")
    readonly_fields = ("user", "new_email", "sent_at", "attempts", "created_at")
    def has_add_permission(self, request):
        return False


@admin.register(Avatar)
class AvatarAdmin(admin.ModelAdmin):
    list_display = ("user", "updated_at")
    search_fields = ("user__username", "user__email")
    list_select_related = ("user",)