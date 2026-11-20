from django.contrib import admin
from .models import (
    DocumentationHmsTenant,
    LandingPageSetting,
    SubscriptionPlan,
    AdvancedFeaturePillar,
    DocumentationSection,
    HospitalTestimonial,
    SubscriptionInquiryLead,
)

@admin.register(DocumentationHmsTenant)
class DocumentationHmsTenantAdmin(admin.ModelAdmin):
    list_display = ('brand_name', 'slug_name', 'user', 'assigned_agent', 'created_at')
    search_fields = ('brand_name', 'slug_name', 'user__username')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(assigned_agent__user=request.user)

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser and not change:
            agent_prof = getattr(request.user, 'agent_profile', None)
            if agent_prof:
                obj.assigned_agent = agent_prof
        super().save_model(request, obj, form, change)


class SubscriptionPlanInline(admin.TabularInline):
    model = SubscriptionPlan
    extra = 0


class AdvancedFeaturePillarInline(admin.TabularInline):
    model = AdvancedFeaturePillar
    extra = 0


class DocumentationSectionInline(admin.StackedInline):
    model = DocumentationSection
    extra = 0

class HospitalTestimonialInline(admin.TabularInline):
    model = HospitalTestimonial
    extra = 0


@admin.register(LandingPageSetting)
class LandingPageSettingAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'contact_phone', 'contact_email', 'updated_at')
    exclude = ('testimonial_quote', 'testimonial_author')
    inlines = [SubscriptionPlanInline, AdvancedFeaturePillarInline, DocumentationSectionInline, HospitalTestimonialInline]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(tenant_identity__assigned_agent__user=request.user)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "tenant_identity" and not request.user.is_superuser:
            kwargs["queryset"] = DocumentationHmsTenant.objects.filter(assigned_agent__user=request.user)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

@admin.register(SubscriptionInquiryLead)
class SubscriptionInquiryLeadAdmin(admin.ModelAdmin):
    list_display = ('hospital_name', 'contact_person', 'phone_number', 'selected_plan', 'is_contacted', 'submitted_at')
    list_editable = ('is_contacted',)
    readonly_fields = ('landing_page', 'hospital_name', 'contact_person', 'phone_number', 'selected_plan', 'message', 'submitted_at')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(landing_page__tenant_identity__assigned_agent__user=request.user)
