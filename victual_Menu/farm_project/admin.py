from django.contrib import admin
from .models import FarmProjectTenant, FarmProjectStoreFront, FarmServiceCategory, FarmProductItem


@admin.register(FarmProjectTenant)
class FarmProjectTenantAdmin(admin.ModelAdmin):
    list_display = ('business_name', 'slug_name', 'user', 'assigned_agent', 'created_at')
    search_fields = ('business_name', 'slug_name')
    prepopulated_fields = {'slug_name': ('business_name',)}


@admin.register(FarmProjectStoreFront)
class FarmProjectStoreFrontAdmin(admin.ModelAdmin):
    list_display = ('tenant_identity', 'whatsapp_number', 'contact_address', 'initialized_at')


@admin.register(FarmServiceCategory)
class FarmServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'store', 'subtitle', 'display_order')
    list_filter = ('store',)
    list_editable = ('display_order',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(FarmProductItem)
class FarmProductItemAdmin(admin.ModelAdmin):
    list_display = ('product_name', 'category', 'price_naira', 'unit_measure', 'delivery_scope', 'is_featured_on_home', 'is_in_stock')
    list_filter = ('category', 'delivery_scope', 'is_in_stock', 'is_featured_on_home', 'store')
    search_fields = ('product_name', 'farm_origin')
    list_editable = ('price_naira', 'is_featured_on_home', 'is_in_stock')
