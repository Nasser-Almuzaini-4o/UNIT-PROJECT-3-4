from django.contrib import admin

from .models import Order, Payment


# Payments inline (read only)
class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    fields = ("moyasar_id", "amount", "status", "created_at")
    readonly_fields = fields
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


# Order admin
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("number", "buyer", "seller", "amount", "status")
    list_filter = ("status", "source")
    search_fields = ("number",)
    list_select_related = ("buyer", "seller")
    readonly_fields = (
        "number", "buyer", "seller", "asset", "auction",
        "amount", "source", "status", "paid_at", "created_at",
    )
    inlines = [PaymentInline]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# Payment admin (read only)
@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("moyasar_id", "order", "amount", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("moyasar_id", "order__number")
    list_select_related = ("order",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False