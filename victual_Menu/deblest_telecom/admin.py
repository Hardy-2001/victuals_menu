from django.contrib import admin
from .models import (
    DeblestTelecomTenant,
    DeblestTelecomStoreFront,
    DeblestServiceDivision,
    DeblestProjectShowcase,
)

@admin.register(DeblestTelecomTenant)
class DeblestTelecomTenantAdmin(admin.ModelAdmin):
    list_display = ('business_name', 'slug_name', 'user', 'assigned_agent', 'created_at')
    search_fields = ('business_name', 'slug_name')
    prepopulated_fields = {'slug_name': ('business_name',)}

@admin.register(DeblestTelecomStoreFront)
class DeblestTelecomStoreFrontAdmin(admin.ModelAdmin):
    list_display = ('tenant_identity', 'founder_name', 'whatsapp_number', 'contact_address', 'initialized_at')

@admin.register(DeblestServiceDivision)
class DeblestServiceDivisionAdmin(admin.ModelAdmin):
    list_display = ('name', 'store', 'subtitle', 'display_order')
    list_filter = ('store',)
    list_editable = ('display_order',)
    prepopulated_fields = {'slug': ('name',)}

@admin.register(DeblestProjectShowcase)
class DeblestProjectShowcaseAdmin(admin.ModelAdmin):
    list_display = ('project_title', 'division', 'location', 'completed_date', 'is_featured')
    list_filter = ('division', 'is_featured', 'store')
    search_fields = ('project_title', 'location', 'client_sector')
    list_editable = ('is_featured',)
