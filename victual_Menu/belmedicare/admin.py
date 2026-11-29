from django.contrib import admin
from .models import (
    BelmedicareHospitalTenant,
    BelmedicareHospitalProfile,
    WebPortalCredential,
    ClinicalStaffProfile,
    PatientEMRProfile,
    DoctorAppointmentManifest,
    NursingStationIntake,
    DoctorConsultationSuite,
    LaboratoryRadiologyManifest,
    PharmacyDispensaryInventory,
    PatientBillingInvoice,
    InpatientWardAdmission,
    SecurityLogTerminal,
    DrugStockCatalogMaster,
    DiagnosticTestCatalogMaster,
    RadiographyCatalogMaster,
    HMOProvider,
    HMOPlan,
    HMOTariffItem,

)

# =========================================================================
# 🏢 PART 1: MASTER IDENTITY VAULT CONTROL PANELS
# =========================================================================

@admin.register(BelmedicareHospitalTenant)
class BelmedicareHospitalTenantAdmin(admin.ModelAdmin):
    """🎛️ SYSTEM MASTER ENTERPRISE IDENTITY CONTROL REGISTRY"""
    list_display = ('business_name', 'slug_name', 'assigned_agent', 'created_at')
    list_filter = ('assigned_agent', 'created_at')
    search_fields = ('business_name', 'slug_name')
    prepopulated_fields = {'slug_name': ('business_name',)}


@admin.register(BelmedicareHospitalProfile)
class BelmedicareHospitalProfileAdmin(admin.ModelAdmin):
    """🎛️ CLINICAL APP GLOBAL VISUAL PANEL SYSTEM"""
    list_display = ('tenant_identity', 'contact_phone', 'contact_email', 'stat_total_patients', 'initialized_at')
    list_filter = ('initialized_at',)
    search_fields = ('tenant_identity__business_name', 'contact_email', 'contact_phone')

    fieldsets = (
        ('🔒 Core Identity Link', {
            'fields': ('tenant_identity',)
        }),
        ('📞 Showroom Communications Radar', {
            'fields': ('contact_phone', 'contact_email', 'contact_address', 'hospital_logo')
        }),
        ('🎨 Home Page Welcome Stage Accents', {
            'fields': ('hero_title', 'hero_subtitle', 'hero_banner_image')
        }),
        ('📊 Operational System Metrics Counters', {
            'fields': ('stat_total_patients', 'stat_appointments_today', 'stat_reports_generated', 'stat_active_beds')
        }),
        ('🤖 GROQ AI CLINICAL MONITOR', {
            'fields': ('groq_api_key',),
        }),
        ("👑 SAAS SUBSCRIPTION PLAN FEATURE LOCKS", {
            "fields": (
                "allow_ai_vitals_monitor",
                "allow_patient_portals",
                "allow_whatsapp_broadcast",
                "allow_excel_bulk_import",
            )
        }),

    )


@admin.register(WebPortalCredential)
class WebPortalCredentialAdmin(admin.ModelAdmin):
    """🔒 ISOLATED SECURITY CREDENTIAL PANEL: Manages web-only portal credentials"""
    list_display = (
        'portal_username',
        'portal_functional_role',
        'has_laboratory_access',
        'has_pharmacy_access',
        'has_billing_access',
        'profile',
        'created_at',
    )
    list_filter = (
        'portal_functional_role',
        'has_laboratory_access',
        'has_pharmacy_access',
        'has_billing_access',
        'profile',
    )
    search_fields = ('portal_username',)
    ordering = ('portal_username',)

    fieldsets = (
        ('🔒 Security Credentials', {
            'fields': ('profile', 'portal_username', 'portal_password', 'portal_functional_role')
        }),
        ('🔬 Departmental Tab Permission Overrides', {
            'fields': ('has_laboratory_access', 'has_pharmacy_access', 'has_billing_access', 'has_radiography_access',
                       'has_appointments_access'),
            'description': '🟢 Check these boxes to dynamically force the Laboratory, Pharmacy, Billing, Radiography, or Appointments tabs to appear inside this specific user account sidebar.'
        }),

        ('🎨 Avatar', {
            'fields': ('profile_picture_image',),
            'classes': ('collapse',),
        }),
    )


@admin.register(ClinicalStaffProfile)
class ClinicalStaffProfileAdmin(admin.ModelAdmin):
    """👥 CLINICAL EMPLOYEES LEDGER: Binds employee identity metadata with custom web keys"""
    list_display = ('staff_full_name', 'staff_functional_role', 'portal_account', 'is_on_duty')
    list_filter = ('staff_functional_role', 'is_on_duty', 'profile')
    search_fields = ('staff_full_name', 'medical_license_number')


@admin.register(PatientEMRProfile)
class PatientEMRProfileAdmin(admin.ModelAdmin):
    """🎛️ CENTRAL ELECTRONIC HEALTH RECORDS VAULT PANEL"""
    list_display = ('patient_full_name', 'folder_number', 'profile', 'gender', 'blood_group', 'genotype', 'registered_at')
    list_filter = ('gender', 'blood_group', 'genotype', 'profile', 'registered_at')
    search_fields = ('patient_full_name', 'folder_number', 'patient_phone', 'patient_email')

    fieldsets = (
        ('👤 Patient Permanent Identity', {
            'fields': ('profile', 'folder_number', 'patient_full_name', 'gender', 'date_of_birth')
        }),
        ('📞 Communication & Address Metrics', {
            'fields': ('patient_phone', 'patient_email', 'residential_address')
        }),
        ('🩸 Vital Health Parameters & Caveats', {
            'fields': ('blood_group', 'genotype', 'known_allergies')
        }),
    )


@admin.register(DoctorAppointmentManifest)
class DoctorAppointmentManifestAdmin(admin.ModelAdmin):
    """🎛️ MEDICAL CALENDAR & PATIENT ROOM QUEUE TRACKER"""
    list_display = ('patient', 'assigned_clinician', 'appointment_date', 'time_slot_hour', 'appointment_status', 'profile')
    list_filter = ('appointment_status', 'appointment_date', 'profile')
    search_fields = ('patient__patient_full_name', 'assigned_clinician__staff_full_name', 'visit_purpose_notes')


# =========================================================================
# 🌡️ PART 3: CLINICAL OPERATIONS & FINANCIAL LEDGERS (UN-NESTED FIX)
# =========================================================================

@admin.register(NursingStationIntake)
class NursingStationIntakeAdmin(admin.ModelAdmin):
    """🎛️ NURSING STATION TRIAGE VITALS MANAGEMENT PANEL"""
    list_display = ('patient', 'logged_by', 'blood_pressure_systolic', 'blood_pressure_diastolic', 'body_temperature_celsius', 'recorded_at', 'profile')
    list_filter = ('recorded_at', 'profile')
    search_fields = ('patient__patient_full_name', 'logged_by__staff_full_name')


@admin.register(DoctorConsultationSuite)
class DoctorConsultationSuiteAdmin(admin.ModelAdmin):
    """🎛️ DOCTOR CONSULTATION DIAGNOSTIC NOTEBOOK CASE FILES"""
    list_display = ('patient', 'doctor', 'icd10_diagnosis_heading', 'consulted_at', 'profile')
    list_filter = ('consulted_at', 'profile')
    search_fields = ('patient__patient_full_name', 'doctor__staff_full_name', 'icd10_diagnosis_heading', 'chief_complaints_text')


@admin.register(LaboratoryRadiologyManifest)
class LaboratoryRadiologyManifestAdmin(admin.ModelAdmin):
    """🎛️ DIAGNOSTIC LABORATORY & RADIOLOGY WORKFLOW CONTROL PANELS"""
    list_display = ('test_investigation_name', 'priority_tier', 'operational_state', 'is_critical_alert', 'processed_by', 'logged_at', 'profile')
    list_filter = ('priority_tier', 'operational_state', 'is_critical_alert', 'profile', 'logged_at')
    search_fields = ('test_investigation_name', 'consultation__patient__patient_full_name', 'laboratory_findings_copy')


@admin.register(PharmacyDispensaryInventory)
class PharmacyDispensaryInventoryAdmin(admin.ModelAdmin):
    """🎛️ PHARMACY DIGITAL DISPENSARY STOCK ADJUSTMENT LEDGERS"""
    list_display = ('medication_brand_name', 'quantity_to_dispense', 'is_dispensed_cleared', 'pharmacist_on_duty', 'issued_at', 'profile')
    list_filter = ('is_dispensed_cleared', 'profile', 'issued_at')
    search_fields = ('medication_brand_name', 'consultation__patient__patient_full_name', 'dosage_frequency_copy')


@admin.register(PatientBillingInvoice)
class PatientBillingInvoiceAdmin(admin.ModelAdmin):
    """🎛️ BILLING, REVENUE COUNTERS, & HMO LEDGER MANAGEMENT PANEL"""
    list_display = ('id', 'patient', 'bill_total_amount', 'payment_method', 'invoice_state', 'hmo_authorization_code', 'created_date', 'profile')
    list_filter = ('payment_method', 'invoice_state', 'profile', 'created_date')
    search_fields = ('id', 'patient__patient_full_name', 'invoice_description', 'hmo_authorization_code')


@admin.register(InpatientWardAdmission)
class InpatientWardAdmissionAdmin(admin.ModelAdmin):
    """🎛️ INPATIENT WARD ACCOMMODATION & ACTIVE BED OCCUPANCY DECK"""
    list_display = ('patient', 'ward_type_category', 'assigned_bed_number', 'is_actively_occupied', 'admitted_at', 'dispatched_at_date', 'profile')
    list_filter = ('ward_type_category', 'is_actively_occupied', 'profile')
    search_fields = ('assigned_bed_number', 'clinical_admission_reason', 'patient__patient_full_name')

    def dispatched_at_date(self, obj):
        return obj.discharged_at if obj.discharged_at else "Still Admitted"
    dispatched_at_date.short_description = "Discharged Date"


@admin.register(SecurityLogTerminal)
class SecurityLogTerminalAdmin(admin.ModelAdmin):
    """🛡️ SECURITY DESK CONTROLLER: Audits structural logs, visitor traffic parameters, and minor cash slips"""
    list_display = ('log_category', 'entry_description', 'log_expense_amount', 'recorded_at')
    list_filter = ('log_category', 'profile')
    search_fields = ('entry_description',)


# =========================================================================
# 📦 PHARMACY & LABORATORY MASTER CATALOGS
# =========================================================================

@admin.register(DrugStockCatalogMaster)
class DrugStockCatalogAdmin(admin.ModelAdmin):
    list_display = ('drug_name', 'category', 'dosage_form', 'strength', 'stock_quantity', 'price', 'expiry_date')
    list_filter = ('category', 'expiry_date')
    search_fields = ('drug_name', 'supplier')
    ordering = ('drug_name',)


@admin.register(DiagnosticTestCatalogMaster)
class DiagnosticTestCatalogAdmin(admin.ModelAdmin):
    list_display = ('test_name', 'test_category', 'base_price', 'normal_reference_range', 'sample_type_required')
    list_filter = ('test_category',)
    search_fields = ('test_name',)
    ordering = ('test_category', 'test_name')

@admin.register(RadiographyCatalogMaster)
class RadiographyCatalogMasterAdmin(admin.ModelAdmin):
    """🩻 ADMIN RADIOGRAPHY INVENTORY: Manages X-Ray, Ultrasound, CT & MRI catalog items"""
    list_display = ('scan_name', 'modality_type', 'scan_price', 'profile', 'created_at')
    list_filter = ('modality_type', 'profile')
    search_fields = ('scan_name',)
    ordering = ('scan_name',)


@admin.register(HMOProvider)
class HMOProviderAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'contact_phone', 'is_active', 'profile')
    list_filter = ('is_active', 'profile')
    search_fields = ('name', 'code')


@admin.register(HMOPlan)
class HMOPlanAdmin(admin.ModelAdmin):
    list_display = ('plan_name', 'provider', 'hmo_coverage_pct', 'patient_copay_pct', 'annual_limit', 'is_active', 'profile')
    list_filter = ('provider', 'is_active', 'profile')
    search_fields = ('plan_name', 'provider__name')

@admin.register(HMOTariffItem)
class HMOTariffItemAdmin(admin.ModelAdmin):
    list_display = ('service_name', 'category', 'plan', 'normal_price', 'hmo_tariff_price', 'hmo_pays_amount', 'patient_pays_amount')
    list_filter = ('category', 'plan__provider', 'plan')
    search_fields = ('service_name', 'plan__plan_name', 'plan__provider__name')
