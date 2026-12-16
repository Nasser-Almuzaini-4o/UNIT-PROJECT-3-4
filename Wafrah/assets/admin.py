from django.contrib import admin



from .models import Asset, AssetImage, Category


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