from django.contrib import admin



from .models import Asset, AssetImage, Category, Favorite

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")


class AssetImageInline(admin.TabularInline):
    model = AssetImage
    extra = 1
    fields = ("image", "order")


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("title", "institution", "category", "sale_type", "status")
    search_fields = ("title",)
    list_filter = ("status", "category", "sale_type")
    list_select_related = ("institution", "category")
    inlines = [AssetImageInline]



@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "asset", "created_at")
    search_fields = ("user__username", "asset__title")
    list_select_related = ("user", "asset")
    readonly_fields = ("user", "asset", "created_at")

    def has_add_permission(self, request):
        return False