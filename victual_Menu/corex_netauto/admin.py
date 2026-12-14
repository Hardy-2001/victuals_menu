from django.contrib import admin
from .models import (
    NetAutoTenant,
    NetAutoWorkspace,
    NetworkDevice,
    MonitoredLink,
    ConfigBackup,
    AutomationAuditLog,
)
from .models import NetAutoStaffUser

# ==============================================================================
# 🏢 PART 1: CORE NETAUTO MULTI-TENANT IDENTITY & WORKSPACE PROFILE
# ==============================================================================

@admin.register(NetAutoTenant)
class NetAutoTenantAdmin(admin.ModelAdmin):
    list_display = ('organization_name', 'tenant_slug', 'user', 'assigned_agent', 'created_at')
    search_fields = ('organization_name', 'tenant_slug', 'user__username', 'assigned_agent__user__username')
    prepopulated_fields = {'tenant_slug': ('organization_name',)}

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(assigned_agent__user=request.user)


@admin.register(NetAutoWorkspace)
class NetAutoWorkspaceAdmin(admin.ModelAdmin):
    list_display = ('organization_name', 'execution_mode', 'voice_alarm_enabled', 'initialized_at')
    list_filter = ('execution_mode', 'voice_alarm_enabled')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(tenant_identity__user=request.user)


# ==============================================================================
# 🖥️ PART 2: MANAGED NETWORK DEVICES, LINKS, BACKUPS & AUDIT LOGS
# ==============================================================================

@admin.register(NetworkDevice)
class NetworkDeviceAdmin(admin.ModelAdmin):
    list_display = ('hostname', 'ip_address', 'role', 'device_type', 'protocol', 'is_simulated', 'is_online', 'last_checked')
    list_filter = ('role', 'device_type', 'protocol', 'is_simulated', 'is_online')
    search_fields = ('hostname', 'ip_address', 'workspace__tenant_identity__organization_name')
    list_editable = ('is_simulated', 'is_online')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(workspace__tenant_identity__user=request.user)


@admin.register(MonitoredLink)
class MonitoredLinkAdmin(admin.ModelAdmin):
    list_display = ('branch_name', 'target_ip', 'interface_name', 'status', 'latency_ms', 'packet_loss_pct', 'alarm_acknowledged')
    list_filter = ('status', 'alarm_acknowledged')
    search_fields = ('branch_name', 'target_ip')
    list_editable = ('status', 'latency_ms', 'alarm_acknowledged')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(workspace__tenant_identity__user=request.user)


@admin.register(ConfigBackup)
class ConfigBackupAdmin(admin.ModelAdmin):
    list_display = ('device', 'trigger_type', 'created_at')
    list_filter = ('trigger_type', 'device')
    search_fields = ('device__hostname', 'config_text')
    readonly_fields = ('created_at',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(workspace__tenant_identity__user=request.user)


@admin.register(AutomationAuditLog)
class AutomationAuditLogAdmin(admin.ModelAdmin):
    list_display = ('action_title', 'device', 'protocol_used', 'status', 'executed_by', 'created_at')
    list_filter = ('protocol_used', 'status')
    search_fields = ('action_title', 'commands_sent', 'output_log')
    readonly_fields = ('created_at',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(workspace__tenant_identity__user=request.user)




@admin.register(NetAutoStaffUser)
class NetAutoStaffUserAdmin(admin.ModelAdmin):
    list_display = ("username", "full_name", "tenant", "email", "is_approved", "created_at")
    list_editable = ("is_approved",)
    list_filter = ("is_approved", "tenant", "created_at")
    search_fields = ("username", "full_name", "email", "tenant__organization_name", "tenant__tenant_slug")
    ordering = ("is_approved", "-created_at")
    actions = ["approve_selected_staff"]

    readonly_fields = ("password_hash", "created_at")
    fields = ("tenant", "full_name", "username", "email", "role_title", "is_approved", "created_at")

    @admin.action(description="✅ Approve selected tenant staff accounts")
    def approve_selected_staff(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(request, f"Approved {updated} tenant staff account(s). They can now sign in to their subdomain.")
