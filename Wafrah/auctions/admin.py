from django.contrib import admin

from .models import Auction, Bid


# Bids inline (read only)
class BidInline(admin.TabularInline):
    model = Bid
    extra = 0
    fields = ("bidder", "amount", "created_at")
    readonly_fields = fields
    can_delete = False
    ordering = ("-amount",)

    def has_add_permission(self, request, obj=None):
        return False


# Auction admin
@admin.register(Auction)
class AuctionAdmin(admin.ModelAdmin):
    list_display = ("asset", "current_amount", "ends_at", "status")
    list_filter = ("status",)
    search_fields = ("asset__title",)
    list_select_related = ("asset",)
    readonly_fields = ("current_amount", "created_at")
    inlines = [BidInline]


# Bid admin (read only)
@admin.register(Bid)
class BidAdmin(admin.ModelAdmin):
    list_display = ("auction", "bidder", "amount", "created_at")
    search_fields = ("bidder__username", "auction__asset__title")
    list_select_related = ("auction__asset", "bidder")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False