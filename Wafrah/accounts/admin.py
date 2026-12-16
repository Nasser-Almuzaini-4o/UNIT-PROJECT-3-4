from django.contrib import admin

from django.utils import timezone

from .models import IndividualProfile, InstitutionProfile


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