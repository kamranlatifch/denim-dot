from django.contrib import admin

from .models import Category, Department, Fit, Product, ProductImage, SizeSystem, StockItem, Wash


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0


class StockItemInline(admin.TabularInline):
    model = StockItem
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "category", "fit", "wash", "price", "is_live")
    list_filter = ("is_live", "category", "fit", "wash")
    search_fields = ("code", "name")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline, StockItemInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "department", "size_system", "show_in_menu", "is_active")
    prepopulated_fields = {"slug": ("name",)}


for model in (Department, Fit, Wash):
    admin.site.register(model, type(f"{model.__name__}Admin", (admin.ModelAdmin,), {"prepopulated_fields": {"slug": ("name" if model is not Department else "label",)}}))
admin.site.register(SizeSystem)
