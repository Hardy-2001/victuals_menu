from django.db import models
from django.contrib.auth.models import User

# =========================================================================
# 🏢 PART 1: MULTI-TENANT ISOLATED IDENTITY VAULTS (MEDICAL MANAGEMENT)
# =========================================================================

class BelmedicareHospitalTenant(models.Model):
    """
    🗄️ ISOLATED BELMEDICARE ENTERPRISE IDENTITY VAULT
    Anchors core hospital merchant credentials, unique workspace subdomains, and field agents.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="User Account")
    business_name = models.CharField(max_length=120, unique=True, verbose_name="Hospital Facility Name")
    slug_name = models.SlugField(max_length=120, unique=True, help_text="e.g., belmedicare-lekki, prime-care")

    # Links this medical centre back to your central platform agent tracking system
    assigned_agent = models.ForeignKey(
        'super_admin.AgentProfile',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='belmedicare_onboarded_hospitals',
        help_text="The field agent tracking this premium hospital profile registry",
        verbose_name="Assigned Agent"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Belmedicare Hospital Tenant"
        verbose_name_plural = "Belmedicare Hospital Tenants"

    def __str__(self):
        return f"{self.business_name} ({self.slug_name})"


class BelmedicareHospitalProfile(models.Model):
    """
    💎 PREMIUM CLINICAL APP VISUAL CONTROL DECK FOR BELMEDICARE
    Houses global brand headers, emergency contact parameters, hero metrics,
    and operational details manageable per sub-tenant registry.
    """
    tenant_identity = models.OneToOneField(
        BelmedicareHospitalTenant,
        on_delete=models.CASCADE,
        related_name='studio_profile',  # Natively matches your subdomain middleware hooks
        verbose_name="SaaS Identity Link"
    )

    # Global Communication Fallbacks
    contact_email = models.EmailField(default="info@belmedicare.ng", verbose_name="Official Support Email")
    contact_phone = models.CharField(max_length=50, default="+234 (0) 803 300 4000", verbose_name="Emergency / Reception Line")
    contact_address = models.CharField(max_length=255, default="Eti-Osa, Lekki, Lagos, Nigeria", verbose_name="Physical Facility Address")
    hospital_logo = models.ImageField(upload_to='belmedicare_logos/', blank=True, null=True, verbose_name="Hospital Logo Graphic")

    # Main Hero Showcase Accents (Dashboard Welcome Layout)
    hero_title = models.CharField(max_length=150, default="Belmedicare Medical Centre", verbose_name="Hero Title Main Headline")
    hero_subtitle = models.CharField(max_length=255, default="Providing Ultra-Modern Clinical Services & Exceptional Patient Care Tailored For You.", verbose_name="Hero Subtitle Copy Block")
    hero_banner_image = models.ImageField(upload_to='belmedicare_banners/', blank=True, null=True, verbose_name="Dashboard Header Background Banner")

    # Counter Metrics Row (Matches your reference dashboard counters)
    stat_total_patients = models.CharField(max_length=40, default="0", verbose_name="Stat Counter: Total Patients")
    stat_appointments_today = models.CharField(max_length=40, default="0", verbose_name="Stat Counter: Appointments Today")
    stat_reports_generated = models.CharField(max_length=40, default="0", verbose_name="Stat Counter: Reports Generated")
    stat_active_beds = models.CharField(max_length=40, default="0", verbose_name="Stat Counter: Bed Occupancy Logs")

    groq_api_key = models.CharField(max_length=255, blank=True, null=True, verbose_name="Groq AI API Key (gsk_...)")
    whatsapp_gateway_webhook = models.CharField(max_length=500, blank=True, null=True, verbose_name="Optional WhatsApp API Webhook URL")


    initialized_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-initialized_at']
        verbose_name = "Belmedicare Hospital Profile"
        verbose_name_plural = "Belmedicare Hospital Profiles"

    @property
    def user(self): return self.tenant_identity.user

    @property
    def business_name(self): return self.tenant_identity.business_name

    @property
    def slug_name(self): return self.tenant_identity.slug_name

    def __str__(self):
        return f"{self.tenant_identity.business_name} — Hospital Control Deck"

    # 👑 SAAS SUBSCRIPTION PLAN FEATURE LOCKS (Controlled by Superuser in Django Admin)
    allow_ai_vitals_monitor = models.BooleanField(
        default=True,
        verbose_name="Premium: AI Remote Vitals Monitor",
        help_text="Enables Groq AI vitals analysis and doctor cockpit critical alerts."
    )
    allow_patient_portals = models.BooleanField(
        default=True,
        verbose_name="Premium: Patient Personal Health Portals",
        help_text="Allows Hospital Admin to create and manage patient self-care portal accounts."
    )
    allow_whatsapp_broadcast = models.BooleanField(
        default=True,
        verbose_name="Premium: WhatsApp Patient Broadcast",
        help_text="Enables the WhatsApp Broadcast outreach tab for Reception, Admin, and permitted staff."
    )
    allow_excel_bulk_import = models.BooleanField(
        default=True,
        verbose_name="Premium: Bulk Excel Data Importer",
        help_text="Enables 1-Click Excel bulk upload for Patient records and Pharmacy Drug inventory."
    )



# =========================================================================
# 🔒 PART 2: ROLE-BASED ACCESS CONTROL STAFF PROFILES (PHARMACY INTEGRATED)
# =========================================================================

class WebPortalCredential(models.Model):
    """🔒 ISOLATED PORTAL ACCOUNTS: Web-only access keys with zero Django Admin permissions"""
    ROLE_CHOICES = [
        ('admin', 'Portal Administrator'),
        ('front_desk', 'Reception '),
        ('doctor', 'Medical Doctor'),
        ('nurse', 'Clinical Nurse'),
        ('laboratory', 'Laboratory Scientist'),
        ('pharmacy', 'Pharmacist'),
        ('radiography', 'Radiography'),
        ('management', 'Hospital Management / Director'),

        ('security', 'Facility Security'),
    ]


    profile = models.ForeignKey('BelmedicareHospitalProfile', on_delete=models.CASCADE, related_name='portal_users')
    portal_username = models.CharField(max_length=150, unique=True, verbose_name="Web Portal Username")
    portal_password = models.CharField(max_length=128, verbose_name="Web Portal Password",
                                       help_text="Stored securely for web access.")
    profile_picture_image = models.ImageField(upload_to="staff_avatars/", blank=True, null=True,
                                              verbose_name="Profile Avatar Picture")
    portal_functional_role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='admin',
                                              verbose_name="Portal Access Role")

    # Lab Permission Override Switch
    has_laboratory_access = models.BooleanField(
        default=False,
        verbose_name="Grant Lab Tab Access Override",
        help_text="Enables the Laboratory workbench tab inside this specific staff profile sidebar."
    )

    # 🟢 NEW: Pharmacy Permission Override Switch
    has_pharmacy_access = models.BooleanField(
        default=False,
        verbose_name="Grant Pharmacy Tab Access Override",
        help_text="Enables the Pharmacy dispensary tab inside this specific staff profile sidebar."
    )

    has_billing_access = models.BooleanField(
        default=False,
        verbose_name="Grant Billing Tab Access Override",
        help_text="Enables the Billing & Receipt Desk tab inside this specific staff profile sidebar."
    )

    has_radiography_access = models.BooleanField(
        default=False,
        verbose_name="Grant Radiography Tab Access Override",
        help_text="Enables the Radiography workbench tab inside this specific staff profile sidebar."
    )

    has_appointments_access = models.BooleanField(
        default=False,
        verbose_name="Grant Appointments Tab Access Override",
        help_text="Enables the Appointments booking & schedule tab inside this specific staff profile sidebar."
    )
    has_whatsapp_broadcast_access = models.BooleanField(
        default=False,
        verbose_name="Grant WhatsApp Broadcast Access Override",
        help_text="Enables the WhatsApp Broadcast tab inside this specific staff profile sidebar."
    )


    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Create Web User Card"
        verbose_name_plural = "Create Web User Cards"

    def __str__(self):
        return f"{self.portal_username} ({self.get_portal_functional_role_display()})"


class ClinicalStaffProfile(models.Model):
    """👥 CLINICAL STAFF DATABASE: The core business card tracking employee details"""
    ROLE_MAPPING =[
    ('admin', 'Admin Desk'),
    ('front_desk', 'Reception'),
    ('doctor', 'Medical Doctor'),
    ('nurse', 'Clinical Nurse'),
    ('laboratory', 'Laboratory Scientist'),
    ('radiography','Radiography'),
    ('pharmacy', 'Pharmacist'),
    ('management', 'Hospital Management / Director'),
    ('security', 'Facility Security'),
]
    profile = models.ForeignKey('BelmedicareHospitalProfile', on_delete=models.CASCADE, related_name='hospital_staff')
    portal_account = models.OneToOneField(WebPortalCredential, on_delete=models.SET_NULL, null=True, blank=True,
                                          related_name='employee_details', verbose_name="Linked Web Account")
    staff_full_name = models.CharField(max_length=250, verbose_name="Staff Full Name")
    staff_functional_role = models.CharField(max_length=20, choices=ROLE_MAPPING, default='admin')
    medical_license_number = models.CharField(max_length=100, blank=True, null=True,
                                              verbose_name="Medical License Number (MDCN)")
    staff_age = models.PositiveIntegerField(blank=True, null=True, verbose_name="Age (Years)")
    staff_gender = models.CharField(
        max_length=10,
        choices=[('Male', 'Male'), ('Female', 'Female')],
        blank=True,
        null=True,
        verbose_name="Sex"
    )
    staff_phone = models.CharField(max_length=50, blank=True, null=True, verbose_name="Phone Number")

    is_on_duty = models.BooleanField(default=False, verbose_name="Duty Status Active")

    class Meta:
        verbose_name = "Clinical Staff Account Card"
        verbose_name_plural = "Clinical Staff Account Cards"

    def __str__(self):
        return f"{self.staff_full_name} ({self.get_staff_functional_role_display()})"



class HMOProvider(models.Model):
    """🏥 HOSPITAL HMO & INSURANCE SCHEMES (e.g. Leadway Health, Hygeia, AXA Mansard, NHIA)"""
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='hmo_providers')
    name = models.CharField(max_length=150, verbose_name="HMO Provider Name")
    code = models.CharField(max_length=40, blank=True, null=True, verbose_name="Short Code (e.g. LDW, HYG)")
    contact_phone = models.CharField(max_length=50, blank=True, null=True, verbose_name="HMO Authorization Desk Phone")
    contact_email = models.EmailField(blank=True, null=True, verbose_name="Claims Submission Email")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        unique_together = ('profile', 'name')
        verbose_name = "HMO Provider"
        verbose_name_plural = "HMO Providers"

    def __str__(self):
        return self.name


class HMOPlan(models.Model):
    """💳 HMO PLAN TIERS & COVERAGE SPLITS (e.g. Gold 100%, Silver 80/20, Basic 70/30)"""
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='hmo_plans')
    provider = models.ForeignKey(HMOProvider, on_delete=models.CASCADE, related_name='plans')
    plan_name = models.CharField(max_length=100, verbose_name="Plan Tier Name (e.g. Gold, Silver, Basic)")
    hmo_coverage_pct = models.DecimalField(max_digits=5, decimal_places=2, default=100.00, verbose_name="HMO Coverage (%)")
    patient_copay_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, verbose_name="Patient Co-Pay (%)")
    annual_limit = models.DecimalField( max_digits=14,decimal_places=2,default=0.00,verbose_name="Annual Coverage Limit (₦)")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['provider__name', 'plan_name']
        unique_together = ('provider', 'plan_name')
        verbose_name = "HMO Plan Tier"
        verbose_name_plural = "HMO Plan Tiers"

    def __str__(self):
        return f"{self.provider.name} — {self.plan_name} ({self.hmo_coverage_pct:.0f}% HMO / {self.patient_copay_pct:.0f}% Patient)"

class HMOTariffItem(models.Model):
    """📋 HMO NEGOTIATED SERVICE TARIFF ITEM: Maps Normal Price vs HMO Negotiated Tariff & Co-Pay Split"""
    TARIFF_CATEGORIES = [
        ('Consultation & Lab', 'Consultation & Lab'),
        ('Pharmacy', 'Pharmacy'),
        ('Radiology', 'Radiology'),
        ('Ward & Procedures', 'Ward & Procedures'),
    ]

    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='hmo_tariffs')
    plan = models.ForeignKey(HMOPlan, on_delete=models.CASCADE, related_name='tariff_items')
    category = models.CharField(max_length=60, choices=TARIFF_CATEGORIES, default='Consultation & Lab')
    service_name = models.CharField(max_length=180, verbose_name="Service / Drug / Investigation Name")
    normal_price = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Normal Hospital Price (₦)")
    hmo_tariff_price = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Negotiated HMO Tariff (₦)")
    hmo_pays_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="HMO Pays Amount (₦)")
    patient_pays_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Patient Co-Pay Amount (₦)")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['category', 'service_name']
        unique_together = ('plan', 'category', 'service_name')
        verbose_name = "HMO Tariff Item"
        verbose_name_plural = "HMO Tariff Items"

    def __str__(self):
        return f"{self.plan} — {self.service_name} (Tariff: ₦{self.hmo_tariff_price:,.0f})"

# =========================================================================
# 👤 PART 3: CLINICAL OPERATIONS & PATIENT ELECTRONIC HEALTH RECORDS
# =========================================================================

class PatientEMRProfile(models.Model):
    """
    🩸 CENTRAL PATIENT ELECTRONIC MEDICAL RECORD PROFILE DOSSIER
    Stores complete administrative demographics, secondary attributes, and baseline medical identifiers.
    """
    BLOOD_GROUPS = [
        ('A+', 'A Positive'), ('A-', 'A Negative'),
        ('B+', 'B Positive'), ('B-', 'B Negative'),
        ('O+', 'O Positive'), ('O-', 'O Negative'),
        ('AB+', 'AB Positive'), ('AB-', 'AB Negative')
    ]
    GENOTYPES = [
        ('AA', 'AA'), ('AS', 'AS'),
        ('SS', 'SS'), ('SC', 'SC'), ('AC', 'AC')
    ]
    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female')
    ]
    MARITAL_STATUS_CHOICES = [
        ('single', 'Single'), ('married', 'Married'),
        ('divorced', 'Divorced'), ('widowed', 'Widowed')
    ]

    # --- 🏥 SYSTEM CORE & REGISTRATION METADATA (MANDATORY) ---
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='patient_registry')
    folder_number = models.CharField(max_length=50, db_index=True,
                                     verbose_name="Folder Tracking ID (e.g. LAG/2026/001)")
    patient_full_name = models.CharField(max_length=150, verbose_name="Patient Full Name")
    registered_at = models.DateTimeField(auto_now_add=True, verbose_name="Date Registered")

    # --- 👤 CORE DEMOGRAPHICS (ALL OPTIONAL / NULLABLE TO PREVENT CRASHES) ---
    gender = models.CharField(max_length=2, choices=GENDER_CHOICES, blank=True, null=True, verbose_name="Sex")
    date_of_birth = models.DateField(blank=True, null=True, verbose_name="Date of Birth")
    marital_status = models.CharField(max_length=20, choices=MARITAL_STATUS_CHOICES, blank=True, null=True,
                                      verbose_name="Marital Status")
    occupation = models.CharField(max_length=100, blank=True, null=True, verbose_name="Occupation")
    religion = models.CharField(max_length=100, blank=True, null=True, verbose_name="Religion")

    # --- 📞 CONTACTS & LOCATIONAL JURISDICTIONS (OPTIONAL) ---
    patient_phone = models.CharField(max_length=50, blank=True, null=True, verbose_name="Contact Phone")
    patient_email = models.EmailField(blank=True, null=True, verbose_name="Email Address")
    residential_address = models.CharField(max_length=255, blank=True, null=True, verbose_name="Home Address")
    state_of_origin = models.CharField(max_length=100, blank=True, null=True, verbose_name="State of Origin")
    lga = models.CharField(max_length=100, blank=True, null=True, verbose_name="Local Government Area (LGA)")

    # 🟢 INSURANCE COVERAGE & HMO PIPELINE MATRIX (100% OPTIONAL - FIXED)
    ACCOUNT_TYPE_CHOICES = [
        ('private', 'Private Account (Self-Paying)'),
        ('hmo', 'HMO / National Health Insurance Scheme'),
        ('corporate', 'Corporate / Company Sponsorship')
    ]
    account_type = models.CharField(max_length=30, choices=ACCOUNT_TYPE_CHOICES, default='private',
                                    verbose_name="Account Billing Category")
    hmo_provider_name = models.CharField(max_length=150, blank=True, null=True,
                                         verbose_name="Insurance Provider/HMO Name")

    hmo_provider = models.ForeignKey(
        'HMOProvider',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='enrolled_patients',
        verbose_name="Selected HMO Provider"
    )
    hmo_enrollee_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        db_index=True,
        verbose_name="HMO Enrollee / Policy ID"
    )
    hmo_plan = models.ForeignKey(
        'HMOPlan',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='enrolled_patients',
        verbose_name="Selected HMO Plan Tier"
    )

    # --- 👪 NEXT OF KIN INFORMATION MATRIX (OPTIONAL) ---
    nok_name = models.CharField(max_length=150, blank=True, null=True, verbose_name="Next of Kin Name")
    nok_relationship = models.CharField(max_length=100, blank=True, null=True, verbose_name="Relationship to Patient")
    nok_phone = models.CharField(max_length=50, blank=True, null=True, verbose_name="Next of Kin Phone")
    nok_address = models.CharField(max_length=255, blank=True, null=True, verbose_name="Next of Kin Address")

    # --- 🩺 PERMANENT CLINICAL INDICATORS (OPTIONAL) ---
    blood_group = models.CharField(max_length=4, choices=BLOOD_GROUPS, blank=True, null=True,
                                   verbose_name="Blood Group")
    genotype = models.CharField(max_length=4, choices=GENOTYPES, blank=True, null=True, verbose_name="Genotype")
    known_allergies = models.TextField(default="None Recorded", blank=True, null=True,
                                       verbose_name="Drug / Environmental Allergies")

    class Meta:
        ordering = ['-registered_at']
        unique_together = ('profile', 'folder_number')
        verbose_name = "Patient EMR File"
        verbose_name_plural = "Patient EMR Files"

    def __str__(self):
        return f"{self.patient_full_name} ({self.folder_number})"


class DoctorAppointmentManifest(models.Model):
    """
    📅 SCHEDULING SLOTS & CHECK-IN QUEUES
    Coordinates clinician calendar workflows and active reception rooms.
    """
    STATUS_CHOICES = [('scheduled', 'Scheduled Booking'), ('checked_in', 'Checked In / Waiting room'),
                      ('completed', 'Consultation Finished'), ('cancelled', 'Cancelled appointment')]

    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='appointments')
    patient = models.ForeignKey(PatientEMRProfile, on_delete=models.CASCADE, related_name='booking_history')
    assigned_clinician = models.ForeignKey(ClinicalStaffProfile, on_delete=models.CASCADE,
                                           limit_choices_to={'staff_functional_role': 'doctor'},
                                           verbose_name="Consulting Doctor")
    appointment_date = models.DateField(verbose_name="Appointment Date")
    time_slot_hour = models.TimeField(verbose_name="Scheduled Time Slot")
    appointment_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    visit_purpose_notes = models.CharField(max_length=255, blank=True, null=True,
                                           verbose_name="Reason for Visit Summary")

    class Meta:
        ordering = ['appointment_date', 'time_slot_hour']
        verbose_name = "Appointment Log Card"
        verbose_name_plural = "Appointment Log Cards"

    def __str__(self):
        return f"{self.patient.patient_full_name} vs Dr. {self.assigned_clinician.staff_full_name} ({self.appointment_date})"


# =========================================================================
# 🌡️ PART 4: NURSING STATION INTAKE & TRIAGE VITALS (UPDATED VERSION)
# =========================================================================

class NursingStationIntake(models.Model):
    """
    🌡️ NURSING VITALS ACQUISITION SHEET
    Stores biometric inputs logged before the patient steps into consultation rooms.
    """
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='nursing_vitals')
    patient = models.ForeignKey(PatientEMRProfile, on_delete=models.CASCADE, related_name='vitals_history')

    # Keeping this optional to prevent save failures when an automated script or admin boards a patient
    logged_by = models.ForeignKey(
        ClinicalStaffProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'staff_functional_role': 'nurse'},
        verbose_name="Triage Nurse"
    )

    # 🟢 FLEXIBLE FALLBACK STRINGS: Perfectly maps to your dashboard inputs and avoids text crashes!
    weight = models.CharField(max_length=50, blank=True, null=True, help_text="e.g. 72.5 kg",
                              verbose_name="Weight (Text Entry)")
    height = models.CharField(max_length=50, blank=True, null=True, help_text="e.g. 175 cm",
                              verbose_name="Height (Text Entry)")
    blood_pressure = models.CharField(max_length=50, blank=True, null=True, help_text="e.g. 120/80",
                                      verbose_name="Blood Pressure (Text Entry)")

    # Original granular math metric structures preserved safely for clinical records
    blood_pressure_systolic = models.IntegerField(blank=True, null=True, help_text="e.g. 120",
                                                  verbose_name="Systolic BP (mmHg)")
    blood_pressure_diastolic = models.IntegerField(blank=True, null=True, help_text="e.g. 80",
                                                   verbose_name="Diastolic BP (mmHg)")
    body_temperature_celsius = models.DecimalField(max_digits=4, decimal_places=1, blank=True, null=True,
                                                   help_text="e.g. 36.5", verbose_name="Temperature (°C)")
    pulse_rate_bpm = models.IntegerField(blank=True, null=True, help_text="e.g. 72", verbose_name="Pulse Rate (BPM)")
    respiratory_rate_cpm = models.IntegerField(default=16, blank=True, null=True, verbose_name="Respiratory Rate (CPM)")
    body_weight_kg = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True,
                                         verbose_name="Body Weight (kg)")
    # 🟢 ADDED TO FIX TYPEERROR CRASH:
    spo2 = models.IntegerField(blank=True, null=True, help_text="Oxygen Saturation e.g. 98%", verbose_name="SpO2 (%)")


    recorded_at = models.DateTimeField(auto_now_add=True)
    doctor_opened_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-recorded_at']
        verbose_name = "Nursing Intake Vitals"
        verbose_name_plural = "Nursing Intake Vitals"

    def __str__(self):
        return f"Vitals: {self.patient.patient_full_name} ({self.recorded_at.strftime('%d/%m/%Y')})"

# =========================================================================
# 🩺 PART 5: CLINICAL DIAGNOSTICS, DISPENSARY, BILLING, & ADMISSIONS
# =========================================================================

class DoctorConsultationSuite(models.Model):
    """
    🩺 DOCTOR DIAGNOSTIC ENVELOPE RECORD
    Ties complete multi-tab physician examination case sheets straight to permanent health database records.
    """
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='clinical_consultations')
    patient = models.ForeignKey(PatientEMRProfile, on_delete=models.CASCADE, related_name='consultation_history')
    doctor = models.ForeignKey(ClinicalStaffProfile, on_delete=models.CASCADE, limit_choices_to={'staff_functional_role': 'doctor'})
    vitals_intake = models.OneToOneField(NursingStationIntake, on_delete=models.SET_NULL, null=True, blank=True)

    # --- 📑 WORKSPACE SUB-TAB 1: CLINICAL HISTORY ATTACHMENTS ---
    chief_complaints_text = models.TextField(verbose_name="Patient Presenting Symptoms / Chief Complaints")
    history_of_present_illness = models.TextField(blank=True, null=True, verbose_name="History of Present Illness (HPI)")
    past_medical_history = models.TextField(blank=True, null=True, verbose_name="Past Medical & Surgical History")

    # --- 🩺 WORKSPACE SUB-TAB 2: EXAMINATIONS & EVALUATIONS ---
    clinical_examination_notes = models.TextField(verbose_name="General Physical Examination Findings")
    systemic_review_notes = models.TextField(blank=True, null=True, verbose_name="Systemic Clinical Reviews")

    # --- 🧫 WORKSPACE SUB-TAB 3: DIAGNOSTIC ASSESSMENTS ---
    icd10_diagnosis_heading = models.CharField(max_length=200, help_text="e.g., Severe Malaria (B54), Essential Hypertension (I10)", verbose_name="ICD-10 Clinical Diagnosis")
    diagnostic_management_notes = models.TextField(blank=True, null=True, verbose_name="Diagnostic Notes & Directives")

    # --- 🔬 WORKSPACE SUB-TAB 4: DIAGNOSTIC INVESTIGATIONS ---
    ordered_investigations = models.TextField(blank=True, null=True, help_text="Laboratory panels or radiology requests", verbose_name="Ordered Investigations Log")

    # --- 💊 WORKSPACE SUB-TAB 5: DISPENSARY PRESCRIPTIONS ---
    treatment_plan_summary = models.TextField(verbose_name="General Case Management Summary Plan")
    prescription_order_lines = models.TextField(blank=True, null=True, help_text="Drug dosing instruction line rows", verbose_name="Rx Prescription Lines")

    consulted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-consulted_at']
        verbose_name = "Clinical Case Sheet File"
        verbose_name_plural = "Clinical Case Sheet Files"

    def __str__(self):
        return f"Notes: {self.patient.patient_full_name} by Dr. {self.doctor.staff_full_name}"

class LaboratoryRadiologyManifest(models.Model):
    """
    🔬 LABORATORY & RADIOLOGY DIAGNOSTIC WORKFLOW
    Drives critical dashboard warning alerts by tracking lab requests and results.
    """
    PRIORITY_CHOICES = [('routine', 'Routine Test'), ('urgent', 'Urgent Dispatch'),
                        ('stat', 'Critical / STAT emergency')]
    STATUS_CHOICES = [('pending', 'Pending Sample Collection'), ('processing', 'Sample In Lab Machine Processing'),
                      ('completed', 'Results Approved & Logged')]

    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='laboratory_orders')
    consultation = models.ForeignKey(DoctorConsultationSuite, on_delete=models.CASCADE, related_name='lab_requests')
    test_investigation_name = models.CharField(max_length=150,
                                               help_text="e.g., Full Blood Count, MP, Urinalysis, Pelvic Scan")
    priority_tier = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='routine')
    operational_state = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    laboratory_findings_copy = models.TextField(blank=True, null=True,
                                                verbose_name="Lab Scientist Quantitative Findings")
    is_critical_alert = models.BooleanField(default=False, verbose_name="Flag As High-Risk Critical Result Warning")
    processed_by = models.ForeignKey(ClinicalStaffProfile, on_delete=models.SET_NULL, null=True, blank=True,
                                     limit_choices_to={'staff_functional_role': 'laboratory'},
                                     verbose_name="Lab Scientist Account")
    logged_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-logged_at']
        verbose_name = "Laboratory Order Request"
        verbose_name_plural = "Laboratory Order Requests"

    def __str__(self):
        return f"{self.test_investigation_name} ({self.get_operational_state_display()}) — Patient: {self.consultation.patient.patient_full_name}"


class PharmacyDispensaryInventory(models.Model):
    """
    💊 PHARMACY DIGITAL PRESCRIPTION & RETAIL STOCK DRUG VAULT
    Coordinates dynamic drug tracking lines with the main hospital dispensary panel.
    """
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE,
                                related_name='pharmacy_dispensary')
    consultation = models.ForeignKey(DoctorConsultationSuite, on_delete=models.CASCADE,
                                     related_name='prescribed_medications')
    medication_brand_name = models.CharField(max_length=150, verbose_name="Prescribed Drug / Brand Name")
    dosage_frequency_copy = models.CharField(max_length=150, help_text="e.g., 500mg Tab TDS x 5 Days",
                                             verbose_name="Prescription Dosage Instruction")

    quantity_to_dispense = models.IntegerField(default=1, verbose_name="Packs / Ampoules Total Count")
    is_dispensed_cleared = models.BooleanField(default=False, verbose_name="Dispensed by Pharmacist Out of Barn")
    pharmacist_on_duty = models.ForeignKey(ClinicalStaffProfile, on_delete=models.SET_NULL, null=True, blank=True,
                                           limit_choices_to={'staff_functional_role': 'pharmacist'})
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-issued_at']
        verbose_name = "Pharmacy Dispensation Card"
        verbose_name_plural = "Pharmacy Dispensation Cards"

    def __str__(self):
        return f"{self.medication_brand_name} ({'Cleared' if self.is_dispensed_cleared else 'Pending'}) — {self.consultation.patient.patient_full_name}"


class PatientBillingInvoice(models.Model):
    """
    💳 BILLING, HMO, & CASHIER LEDGER DETAILED CARD
    Powers transparent invoice records and revenue counters.
    """
    METHOD_CHOICES = [('cash', 'Cash Depot Payment'), ('pos', 'POS Terminal Swipe'),
                      ('transfer', 'Direct Bank Electronic Transfer'),
                      ('hmo', 'Health Insurance / HMO Corporate Scheme')]
    STATE_CHOICES = [('unpaid', 'Pending Invoice Statement Open'), ('paid', 'Cleared Balance / Receipt Generated')]

    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='billing_ledger')
    patient = models.ForeignKey(PatientEMRProfile, on_delete=models.CASCADE, related_name='invoice_ledger')
    invoice_description = models.CharField(max_length=200, help_text="e.g., General Consultation + Lab Panel Bill")

    bill_total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00,
                                            verbose_name="Total Bill Amount (₦)")
    payment_method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='cash')
    invoice_state = models.CharField(max_length=20, choices=STATE_CHOICES, default='unpaid')
    hmo_authorization_code = models.CharField(max_length=100, blank=True, null=True,
                                              verbose_name="HMO Auth Approval Key Code")

    hmo_portion_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00,
                                             verbose_name="HMO Covered Portion (₦)")
    patient_copay_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00,
                                               verbose_name="Patient Co-Pay Portion (₦)")
    split_mode = models.CharField(max_length=20, default='plan',
                                  verbose_name="Split Mode (plan / hmo_all / patient_all)")

    HMO_CLAIM_STATES = [
        ('pending', 'Pending Review'),
        ('submitted', 'Submitted to HMO'),
        ('paid', 'Approved / Paid'),
        ('rejected', 'Rejected'),
    ]
    hmo_claim_status = models.CharField(
        max_length=20,
        choices=HMO_CLAIM_STATES,
        default='pending',
        verbose_name="HMO Claim Reconciliation Status"
    )
    hmo_claim_updated_at = models.DateTimeField(auto_now=True)

    hmo_claim_batch_code = models.CharField(
        max_length=40,
        blank=True,
        null=True,
        db_index=True,
        verbose_name="Merged HMO Claim Batch ID (e.g. CLM-034)"
    )





    cashier_staff = models.ForeignKey(ClinicalStaffProfile, on_delete=models.SET_NULL, null=True, blank=True,
                                      limit_choices_to={'staff_functional_role': 'receptionist'})
    created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_date']
        verbose_name = "Billing Receipt Invoice"
        verbose_name_plural = "Billing Receipt Invoices"

    def __str__(self):
        try:
            formatted_price = f"{int(self.bill_total_amount):,}"
        except (ValueError, TypeError):
            formatted_price = str(self.bill_total_amount)
        return f"Invoice {self.id}: ₦{formatted_price} ({self.get_invoice_state_display()})"

class InpatientWardAdmission(models.Model):
    """
    🏥 INPATIENT BED OCCUPANCY TRACKER
    Manages active hospital admissions, recovery units, and length of stays.
    """
    WARD_CHOICES = [('general', 'Male / Female General Ward Room'), ('private', 'Luxury Private Suite'),
                    ('icu', 'Intensive Care Unit (ICU)')]

    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='ward_admissions')
    patient = models.ForeignKey(PatientEMRProfile, on_delete=models.CASCADE, related_name='admission_history')
    admitting_clinician = models.ForeignKey(ClinicalStaffProfile, on_delete=models.CASCADE,
                                            limit_choices_to={'staff_functional_role': 'doctor'},
                                            verbose_name="Admitting Physician")

    ward_type_category = models.CharField(max_length=30, choices=WARD_CHOICES, default='general',
                                          verbose_name="Ward Accommodation Category")
    ward_catalog = models.ForeignKey('WardBedCatalogMaster', on_delete=models.SET_NULL, null=True, blank=True)

    bed_unit = models.ForeignKey(
        'HospitalBedUnit',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bed_admissions',
        verbose_name="Assigned Physical Bed Unit"
    )


    daily_rate_snapshot = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    assigned_bed_number = models.CharField(max_length=50, default="Bed-01", verbose_name="Assigned Physical Bed Code")
    clinical_admission_reason = models.TextField(verbose_name="Clinical Indication for Admission / Monitoring Notes")

    # 🟢 FIXED INDENTATION: Safely aligned inside the model class definition scope block!
    is_actively_occupied = models.BooleanField(default=True, verbose_name="Currently Occupying Hospital Bed")
    admitted_at = models.DateTimeField(auto_now_add=True)
    discharged_at = models.DateTimeField(blank=True, null=True, verbose_name="Discharge Approved Timestamp")

    class Meta:
        ordering = ['-admitted_at']
        verbose_name = "Inpatient Admission File"
        verbose_name_plural = "Inpatient Admission Files"

    def __str__(self):
        return f"{self.patient.patient_full_name} — Bed: {self.assigned_bed_number} ({'Active' if self.is_actively_occupied else 'Discharged'})"

class InpatientVitalRoundLog(models.Model):
    """📈 INPATIENT WARD ROUND VITALS & TREATMENT TELEMETRY LOG"""
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='inpatient_vital_logs')
    admission = models.ForeignKey(InpatientWardAdmission, on_delete=models.CASCADE, related_name='vital_rounds')
    recorded_by = models.CharField(max_length=150, default="Clinical Staff")

    temperature_c = models.FloatField(blank=True, null=True)
    systolic_bp = models.PositiveIntegerField(blank=True, null=True)
    diastolic_bp = models.PositiveIntegerField(blank=True, null=True)
    pulse_bpm = models.PositiveIntegerField(blank=True, null=True)
    spo2_pct = models.PositiveIntegerField(blank=True, null=True)
    blood_sugar_mgdl = models.FloatField(blank=True, null=True)
    respiratory_rate = models.PositiveIntegerField(blank=True, null=True)
    pain_level = models.PositiveIntegerField(blank=True, null=True)
    weight_kg = models.FloatField(blank=True, null=True)

    round_note = models.CharField(max_length=255, blank=True, null=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-recorded_at']
        verbose_name = "Inpatient Vital Round Log"
        verbose_name_plural = "Inpatient Vital Round Logs"

    def __str__(self):
        return f"{self.admission.patient.patient_full_name} @ {self.recorded_at:%d %b %H:%M}"


class SecurityLogTerminal(models.Model):
    """🛡️ LOGISTICS LOGS: Specialized facility entries, fuel logs, and incident logs with zero clinical details"""
    LOG_CATEGORIES = [
        ('fuel', 'Fuel / Generator Log'),
        ('maintenance', 'Facility Maintenance Expense'),
        ('incident', 'General Security / Incident Log'),
        ('visitor', 'Visitor Registration Pass'),        # 🌟 Added category constraint
        ('handover', 'Shift Handover Exchange'),          # 🌟 Added category constraint
    ]
    profile = models.ForeignKey('BelmedicareHospitalProfile', on_delete=models.CASCADE, related_name='security_logs')
    log_category = models.CharField(max_length=20, choices=LOG_CATEGORIES, default='incident', verbose_name="Log Category")
    entry_description = models.CharField(max_length=255, verbose_name="Activity / Item Description")
    log_meta_data = models.CharField(max_length=255, blank=True, default="", verbose_name="Log Auxiliary Metadata") # 🌟 New Column added
    log_expense_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Associated Expense (₦)")
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Security Log Terminal Card"
        verbose_name_plural = "Security Log Terminal Cards"

    def __str__(self):
        return f"[{self.get_log_category_display()}] {self.entry_description[:30]} - ₦{self.log_expense_amount}"




# =========================================================================
# 📦 PART 6: CENTRAL PHARMACY STOCK & LABORATORY PROCEDURES MASTER CATALOGS
# =========================================================================

class DrugStockCatalogMaster(models.Model):
    """
    💊 CENTRAL PHARMACEUTICAL BASE INVENTORY CATALOG
    Tracks global stock, batch pricing tiers, dosage categorization, and expiry alerts.
    """
    CATEGORY_CHOICES = [
        ('Analgesic', 'Analgesic'),
        ('Antibiotic', 'Antibiotic'),
        ('Antimalarial', 'Antimalarial'),
        ('Antihypertensive', 'Antihypertensive'),
        ('Vitamin / Supplement', 'Vitamin / Supplement'),
    ]

    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='drug_inventory_master')
    drug_name = models.CharField(max_length=150, verbose_name="Drug / Generic Formulation Name")
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, verbose_name="Pharmaceutical Category")
    dosage_form = models.CharField(max_length=60, default="Tablet", blank=True, null=True, verbose_name="Dosage Form (e.g. Capsule, Syrup)")
    strength = models.CharField(max_length=50, blank=True, null=True, verbose_name="Strength Specification (e.g. 500mg)")

    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Selling Price per Unit (₦)")
    stock_quantity = models.IntegerField(default=0, verbose_name="Current Quantity in Stock Room")
    expiry_date = models.DateField(blank=True, null=True, verbose_name="Batch Expiration Date")
    supplier = models.CharField(max_length=150, blank=True, null=True, verbose_name="Wholesale Supplier / Manufacturer")

    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['drug_name']
        verbose_name = "Central Drug Catalog Row"
        verbose_name_plural = "Central Drug Catalog Rows"

    @property
    def is_expired(self):
        """Dynamic date validation comparison against current clock execution"""
        if not self.expiry_date:
            return False
        from django.utils import timezone
        return self.expiry_date < timezone.now().date()

    def __str__(self):
        return f"{self.drug_name} — Stock Count: {self.stock_quantity}"


class DiagnosticTestCatalogMaster(models.Model):
    """
    🧪 MASTER LABORATORY INVESTIGATIONS MENU LIST
    Establishes the available hospital medical test menu and base procedure prices.
    """
    LAB_CATEGORIES = [
        ('Hematology', 'Hematology / Blood Panels'),
        ('Chemical Pathology', 'Chemical Pathology / Metabolic'),
        ('Microbiology', 'Microbiology / Parasitology'),
        ('Radiology', 'Radiology / Ultrasound & X-Rays'),
    ]

    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='lab_test_catalog')
    test_name = models.CharField(max_length=150, verbose_name="Medical Test / Investigation Name")
    test_category = models.CharField(max_length=50, choices=LAB_CATEGORIES, verbose_name="Laboratory Specialty Group")
    base_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Procedure Cost (₦)")
    normal_reference_range = models.CharField(max_length=150, blank=True, null=True, help_text="e.g. Turnaround Time / Reference Range metrics", verbose_name="Normal Range Reference")
    sample_type_required = models.CharField(max_length=80, blank=True, null=True, verbose_name="Sample Matrix Required")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['test_category', 'test_name']
        verbose_name = "Diagnostic Test Menu Item"
        verbose_name_plural = "Diagnostic Test Menu Items"

    def __str__(self):
        return f"{self.test_name} ({self.get_test_category_display()}) — ₦{self.base_price}"



class RadiographyCatalogMaster(models.Model):
    """🩻 ADMIN RADIOGRAPHY INVENTORY: Master price list for X-Ray, Ultrasound, CT, MRI & Scans"""
    MODALITY_CHOICES = [
        ('xray', 'X-Ray'),
        ('ultrasound', 'Ultrasound Scan'),
        ('ct', 'CT Scan'),
        ('mri', 'MRI Scan'),
        ('ecg', 'ECG / Echo'),
        ('other', 'Other Imaging'),
    ]
    profile = models.ForeignKey('BelmedicareHospitalProfile', on_delete=models.CASCADE, related_name='radiography_catalog')
    scan_name = models.CharField(max_length=180, verbose_name="Radiography / Scan Name")
    modality_type = models.CharField(max_length=30, choices=MODALITY_CHOICES, default='xray')
    scan_price = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Scan Price (₦)")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Radiography Inventory Item"
        verbose_name_plural = "Radiography Inventory Catalog"
        ordering = ['scan_name']

    def __str__(self):
        return f"{self.scan_name} (₦{self.scan_price:,.0f})"



class WardBedCatalogMaster(models.Model):
    WARD_CATEGORIES = (
        ('general', 'General Ward'),
        ('private', 'Private / VIP Room'),
        ('icu', 'Intensive Care Unit (ICU)'),
        ('maternity', 'Maternity Ward'),
        ('pediatric', 'Pediatric Ward'),
        ('isolation', 'Isolation Ward'),
    )
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='ward_bed_catalog')
    ward_name = models.CharField(max_length=120, help_text="e.g., Male General Ward, Executive Private Suite, ICU Bay 1")
    ward_category = models.CharField(max_length=25, choices=WARD_CATEGORIES, default='general')
    daily_bed_rate = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, help_text="Daily accommodation fee in Naira")
    total_beds = models.PositiveIntegerField(default=10, help_text="Total bed capacity in this ward")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.ward_name} ({self.get_ward_category_display()}) - ₦{self.daily_bed_rate}/day"

class HospitalBedUnit(models.Model):
    """🛏️ INDIVIDUAL HOSPITAL BED INVENTORY: Tracks physical beds, rooms, wards, types & daily rates."""
    WARD_NAME_CHOICES = [
        ('General Ward', 'General Ward'),
        ('Male Ward', 'Male Ward'),
        ('Female Ward', 'Female Ward'),
        ('Private Ward', 'Private Ward'),
        ('Semi-Private Ward', 'Semi-Private Ward'),
        ('ICU', 'ICU'),
        ('Maternity Ward', 'Maternity Ward'),
        ('Pediatric Ward', 'Pediatric Ward'),
        ('Surgical Ward', 'Surgical Ward'),
        ('Emergency / Isolation Ward', 'Emergency / Isolation Ward'),
    ]
    BED_TYPE_CHOICES = [
        ('Standard', 'Standard'),
        ('Private', 'Private'),
        ('ICU', 'ICU'),
        ('Maternity', 'Maternity'),
        ('Pediatric', 'Pediatric'),
        ('Semi-Private', 'Semi-Private'),
    ]

    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='hospital_beds')
    bed_code = models.CharField(max_length=30, verbose_name="Bed ID (e.g. BD-001)")
    ward_name = models.CharField(max_length=80, choices=WARD_NAME_CHOICES, default='General Ward')
    room_number = models.CharField(max_length=50, default='101', verbose_name="Room Number")
    bed_type = models.CharField(max_length=40, choices=BED_TYPE_CHOICES, default='Standard')
    daily_rate = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Price Per Day (₦)")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['ward_name', 'room_number', 'bed_code']
        unique_together = ('profile', 'bed_code')
        verbose_name = "Hospital Bed Unit"
        verbose_name_plural = "Hospital Bed Units"

    @property
    def active_admission(self):
        return self.bed_admissions.filter(is_actively_occupied=True).select_related('patient', 'admitting_clinician').first()

    @property
    def is_occupied(self):
        return self.active_admission is not None

    def __str__(self):
        return f"{self.bed_code} — {self.ward_name} (Room {self.room_number})"


class HospitalShiftBroadcast(models.Model):
    """📢 HOSPITAL SHIFT BROADCASTS: Real-time cross-department shift announcements & alerts"""
    CHANNEL_CHOICES = [
        ('all', 'All Staff • Every Department'),
        ('admin', 'Admin Desk Only'),
        ('doctor', 'Medical Doctors Only'),
        ('nurse', 'Nursing Stations Only'),
        ('laboratory', 'Pathology & Laboratory Only'),
        ('radiography', 'Radiography & Imaging Only'),
        ('pharmacy', 'Pharmacy Dispensary Only'),
        ('front_desk', 'Reception & Billing Desk Only'),
        ('security', 'Facility Security Desk Only'),
    ]
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='shift_broadcasts')
    sender_name = models.CharField(max_length=150, default="Hospital Staff")
    sender_role = models.CharField(max_length=60, default="Staff")
    target_channel = models.CharField(max_length=30, choices=CHANNEL_CHOICES, default='all')
    message_body = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-sent_at']
        verbose_name = "Hospital Shift Broadcast"
        verbose_name_plural = "Hospital Shift Broadcasts"

    def __str__(self):
        return f"[{self.target_channel}] {self.sender_name}: {self.message_body[:40]}"







class PatientPortalAccount(models.Model):
    """🏥 PATIENT PORTAL CREDENTIAL: Created inside Admin Dashboard for follow-up home monitoring"""
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='patient_portal_accounts')
    patient = models.OneToOneField(PatientEMRProfile, on_delete=models.CASCADE, related_name='portal_login')
    login_identifier = models.CharField(max_length=100, verbose_name="Patient ID or Phone Number")
    portal_password = models.CharField(max_length=128, verbose_name="Portal Password")
    assigned_doctor = models.ForeignKey(
        ClinicalStaffProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'staff_functional_role': 'doctor'},
        related_name='monitored_patients'
    )
    doctor_home_instructions = models.TextField(
        blank=True,
        null=True,
        default="Record your morning and evening readings daily and stay hydrated."
    )
    ai_health_summary_json = models.TextField(blank=True, null=True)

    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Patient Portal Account"
        verbose_name_plural = "Patient Portal Accounts"

    def __str__(self):
        return f"{self.patient.patient_full_name} ({self.login_identifier})"


class PatientHomeVitalLog(models.Model):
    """📈 HOME VITALS TELEMETRY: Daily self-monitored readings uploaded from patient portal"""
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='home_vital_logs')
    patient = models.ForeignKey(PatientEMRProfile, on_delete=models.CASCADE, related_name='home_vitals')
    blood_sugar_mgdl = models.FloatField(blank=True, null=True, verbose_name="Blood Sugar (mg/dL)")
    systolic_bp = models.PositiveIntegerField(blank=True, null=True, verbose_name="Systolic BP (mmHg)")
    diastolic_bp = models.PositiveIntegerField(blank=True, null=True, verbose_name="Diastolic BP (mmHg)")
    temperature_c = models.FloatField(blank=True, null=True, verbose_name="Temperature (°C)")
    pulse_bpm = models.PositiveIntegerField(blank=True, null=True, verbose_name="Heart Rate (bpm)")
    weight_kg = models.FloatField(blank=True, null=True, verbose_name="Weight (kg)")
    oxygen_saturation_pct = models.PositiveIntegerField(blank=True, null=True, verbose_name="Oxygen Saturation (%)")
    respiratory_rate = models.PositiveIntegerField(blank=True, null=True, verbose_name="Respiratory Rate (/min)")
    pain_level = models.PositiveIntegerField(blank=True, null=True, verbose_name="Pain Level (0-10)")
    peak_flow_lmin = models.PositiveIntegerField(blank=True, null=True, verbose_name="Peak Flow (L/min)")

    patient_note = models.CharField(max_length=255, blank=True, null=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-recorded_at']
        verbose_name = "Patient Home Vital Log"
        verbose_name_plural = "Patient Home Vital Logs"

    def __str__(self):
        return f"Home Vitals: {self.patient.patient_full_name} @ {self.recorded_at:%Y-%m-%d %H:%M}"


class DoctorAIHealthAlert(models.Model):
    """🤖 GROQ AI CLINICAL ALERT: Doctor-only early warning generated from abnormal or rising home vital trends"""
    SEVERITY_CHOICES = [
        ('warning', 'Rising Trend / Elevated'),
        ('critical', 'Urgent / High Spike'),
    ]
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='ai_health_alerts')
    patient = models.ForeignKey(PatientEMRProfile, on_delete=models.CASCADE, related_name='ai_alerts')
    doctor = models.ForeignKey(
        ClinicalStaffProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_patient_alerts'
    )
    severity_level = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='warning')
    ai_summary_text = models.TextField()
    is_acknowledged = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    whatsapp_alert_sent = models.BooleanField(default=False)


    class Meta:
        ordering = ['-created_at']
        verbose_name = "Doctor AI Health Alert"
        verbose_name_plural = "Doctor AI Health Alerts"

    def __str__(self):
        return f"[{self.severity_level.upper()}] {self.patient.patient_full_name}"

class DoctorPatientInstructionNote(models.Model):
    """📩 DOCTOR-TO-PATIENT DIRECT PLAN NOTE: Appears inside Doctor's Plan on Patient Home (capped at 10 per patient)"""
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='patient_doctor_notes')
    patient = models.ForeignKey(PatientEMRProfile, on_delete=models.CASCADE, related_name='doctor_direct_notes')
    doctor = models.ForeignKey(ClinicalStaffProfile, on_delete=models.SET_NULL, null=True, blank=True)
    message_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Doctor-to-Patient Plan Note"
        verbose_name_plural = "Doctor-to-Patient Plan Notes"

    def __str__(self):
        return f"To {self.patient.patient_full_name}: {self.message_text[:30]}"




# =========================================================================
# [ROSTER ENGINE: STEP 1] STAFF DUTY ROSTER & LIVE ATTENDANCE MODEL
# =========================================================================
class StaffDutyRoster(models.Model):
    SHIFT_CHOICES = [
        ('day', 'Day Shift (08:00 - 17:00)'),
        ('night', 'Night Shift (17:00 - 08:00)'),
        ('call24', '24-Hour Call (08:00 - 08:00)'),
        ('morning', 'Morning (07:00 - 14:00)'),
        ('afternoon', 'Afternoon (14:00 - 22:00)'),
        ('off', 'Off Duty'),
    ]

    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='duty_rosters')
    staff = models.ForeignKey(ClinicalStaffProfile, on_delete=models.CASCADE, related_name='shift_schedules')
    shift_date = models.DateField(db_index=True)
    shift_type = models.CharField(max_length=20, choices=SHIFT_CHOICES, default='day')
    custom_start_time = models.TimeField(null=True, blank=True)
    custom_end_time = models.TimeField(null=True, blank=True)
    clocked_in_at = models.DateTimeField(null=True, blank=True)
    clocked_out_at = models.DateTimeField(null=True, blank=True)
    notes = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['shift_date', 'staff__staff_full_name']
        unique_together = ('profile', 'staff', 'shift_date')
        verbose_name = "Staff Duty Roster"
        verbose_name_plural = "Staff Duty Rosters"

    def __str__(self):
        return f"{self.staff.staff_full_name} - {self.shift_date} ({self.shift_type})"


#------ LOGIN ACTIVITY LOG MODEL (RECORDS ALL STAFF LOGINS EVEN IF OFF DUTY) ------#
class StaffPortalLoginLog(models.Model):
    profile = models.ForeignKey(BelmedicareHospitalProfile, on_delete=models.CASCADE, related_name='staff_login_logs')
    staff = models.ForeignKey(ClinicalStaffProfile, on_delete=models.CASCADE, related_name='portal_login_entries')
    logged_in_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-logged_in_at']
        verbose_name = "Staff Portal Login Log"
        verbose_name_plural = "Staff Portal Login Logs"

    def __str__(self):
        return f"{self.staff.staff_full_name} @ {self.logged_in_at:%Y-%m-%d %H:%M}"
