from django.contrib import admin

from .models import Invoice


# Invoice admin (read only)
@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("number", "order", "has_pdf", "emailed_at", "created_at")
    list_filter = ("created_at",)
    search_fields = ("number", "order__number")
    list_select_related = ("order",)
    fields = ("number", "order", "has_pdf", "emailed_at", "created_at")
    readonly_fields = fields

    # PDF exists
    @admin.display(boolean=True, description="ملف PDF")
    def has_pdf(self, obj):
        return bool(obj.pdf)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False