from django.urls import path
from . import views

urlpatterns = [
    # 🏥 1. Core Base Hospital Dashboard Cockpit (Accepts sub-tenant slugs under identical name hooks!)
    path('', views.belmedicare_index_view, name='belmedicare_index_view'),
    path('<slug:slug>/', views.belmedicare_index_view, name='belmedicare_index_view'),

    # 👤 2. Clinical Operations Endpoints (100% Dynamic Slug-Scoped Multi-Tenant Workspace Channels)
    path('<slug:slug>/patients/', views.patient_directory_view, name='patient_directory_view'),
    path('<slug:slug>/vitals/', views.clinical_vitals_view, name='clinical_vitals_view'),
    path('<slug:slug>/consultations/', views.doctor_consultation_view, name='doctor_consultation_view'),

    path('<slug:slug>/profile/', views.staff_profile_view, name='staff_profile_view'),
    path('<slug:slug>/profile/<int:staff_id>/', views.staff_profile_view, name='staff_profile_detail_view'),
    path('<slug:slug>/belmedicare/profile/', views.staff_profile_view,
         name='belmedicare_staff_profile_middleware_fallback'),
    path('<slug:slug>/belmedicare/profile/', views.staff_profile_view,
         name='belmedicare_staff_profile_middleware_fallback'),
    path('<slug:slug>/patient-portal-accounts/', views.admin_patient_portal_accounts_view,
         name='admin_patient_portal_accounts_view'),
    path('<slug:slug>/patient-home/', views.patient_portal_dashboard_view, name='patient_portal_dashboard_view'),
    path('<slug:slug>/patient-logout/', views.patient_portal_logout_view, name='patient_portal_logout_view'),

    path('<slug:slug>/patient-portals/', views.doctor_patient_portals_list_view, name='doctor_patient_portals_list_view'),
    path('<slug:slug>/patients/excel-template/', views.patient_excel_template_download_view,
         name='patient_excel_template_download_view'),
    path('<slug:slug>/patients/excel-import/', views.patient_excel_bulk_import_api_view,
         name='patient_excel_bulk_import_api_view'),
    path('<slug:slug>/pharmacy/excel-template/', views.drug_excel_template_download_view,
         name='drug_excel_template_download_view'),
    path('<slug:slug>/pharmacy/excel-import/', views.drug_excel_bulk_import_api_view,
         name='drug_excel_bulk_import_api_view'),

    # 🔒 Tenant-Scoped Security Gatekeeper Portal Path Endpoint
    path('<slug:slug>/portal/login/', views.belmedicare_login_portal_view, name='belmedicare_login_portal_view'),
    # 🚪 Custom Isolated Web Portal Session Logout Path Endpoint Handle
    path('<slug:slug>/portal/logout/', views.belmedicare_logout_view, name='belmedicare_logout_view'),

    path('<slug:slug>/laboratory/', views.laboratory_radiology_view, name='laboratory_radiology_view'),
    path('<slug:slug>/pharmacy/', views.pharmacy_inventory_view, name='pharmacy_inventory_view'),
    path('<slug:slug>/billing/', views.billing_ledger_view, name='billing_ledger_view'),
    path('<slug:slug>/radiography-dashboard/', views.radiography_dashboard_view, name='radiography_dashboard_view'),
    path('<slug:slug>/radiography/', views.radiography_workbench_view, name='radiography_workbench_view'),

    # =========================================================================
    # 🛡️ THE ULTIMATE SHIELD: Matches your subdomains router middleware's exact fallback structure!
    # =========================================================================
    path('<slug:slug>/staff-accounts/', views.admin_staff_accounts_view, name='admin_staff_accounts_view'),
    path('<slug:slug>/whatsapp-broadcast/', views.whatsapp_broadcast_view, name='whatsapp_broadcast_view'),

    path('<slug:slug>/belmedicare/patients/', views.patient_directory_view,
         name='belmedicare_patients_middleware_fallback'),
    path('<slug:slug>/belmedicare/vitals/', views.clinical_vitals_view, name='belmedicare_vitals_middleware_fallback'),
    path('<slug:slug>/belmedicare/consultations/', views.doctor_consultation_view,
         name='belmedicare_consultations_middleware_fallback'),
    path('<slug:slug>/belmedicare/laboratory/', views.laboratory_radiology_view,
         name='belmedicare_laboratory_middleware_fallback'),
    path('<slug:slug>/belmedicare/pharmacy/', views.pharmacy_inventory_view,
         name='belmedicare_pharmacy_middleware_fallback'),
    path('<slug:slug>/belmedicare/billing/', views.billing_ledger_view, name='belmedicare_billing_middleware_fallback'),
    # 🟢 4 New Independent Side Navigation Drawer Workspace Path Endpoints
    path('<slug:slug>/doctor-roster/', views.doctor_roster_view, name='doctor_roster_view'),
    path('<slug:slug>/clinical-staff/', views.all_staff_view, name='all_staff_view'),
    path('<slug:slug>/appointments-slots/', views.appointments_manifest_view, name='appointments_manifest_view'),
    path('<slug:slug>/drug-stock/', views.drug_inventory_view, name='drug_inventory_view'),
    # 🧪 CENTRAL LABORATORY MENU CATALOG ENDPOINT ROUTE RULE (INLINE SVG ENGINE)
    path('<slug:slug>/test-catalog/', views.test_inventory_view, name='test_inventory_view'),
    path('<slug:slug>/radiography-catalog/', views.radiography_catalog_view, name='radiography_catalog_view'),

    path('<slug:slug>/ward-inventory/', views.ward_inventory_view, name='ward_inventory_view'),
    path('<slug:slug>/belmedicare/ward-inventory/', views.ward_inventory_view,
         name='belmedicare_ward_inventory_middleware_fallback'),

    path('<slug:slug>/hmo-management/', views.hmo_management_view, name='hmo_management_view'),
    path('<slug:slug>/hmo-management/plan/<int:plan_id>/tariffs/', views.hmo_tariff_setup_view,
         name='hmo_tariff_setup_view'),

    path('<slug:slug>/hmo-enrollees/', views.hmo_enrollees_view, name='hmo_enrollees_view'),

    path('<slug:slug>/hmo-billing/', views.hmo_billing_view, name='hmo_billing_view'),
    path('<slug:slug>/hmo-claims/', views.hmo_claims_view, name='hmo_claims_view'),

    # 📸 Interactive Frontend Background Avatar Ajax Image Upload Endpoint Handle
    path('<slug:slug>/portal/avatar-upload/', views.ajax_portal_avatar_upload_view,
         name='ajax_portal_avatar_upload_view'),

    # 🛡️ Dedicated Security Routes (Dashboard for Metrics & Terminal for Inputs)
    path('<slug:slug>/security-dashboard/', views.security_dashboard_view, name='security_dashboard_view'),
    path('<slug:slug>/security-terminal/', views.security_log_view, name='security_log_view'),

    # 🩺 Dedicated Clinical Nurse Routes
    path('<slug:slug>/nurse-dashboard/', views.nurse_dashboard_view, name='nurse_dashboard_view'),

    # 🧪 Dedicated Role-Based Laboratory Dashboard Routes
    path('<slug:slug>/lab-dashboard/', views.lab_dashboard_view, name='lab_dashboard_view'),
    path('<slug:slug>/belmedicare/lab-dashboard/', views.lab_dashboard_view,
         name='belmedicare_lab_dashboard_middleware_fallback'),

    # 💊 NEW: Dedicated Role-Based Pharmacy Dashboard Routes
    path('<slug:slug>/pharmacy-dashboard/', views.pharmacy_dashboard_view, name='pharmacy_dashboard_view'),
    path('<slug:slug>/belmedicare/pharmacy-dashboard/', views.pharmacy_dashboard_view,
         name='belmedicare_pharmacy_dashboard_middleware_fallback'),
    path('<slug:slug>/reception-dashboard/', views.reception_dashboard_view, name='reception_dashboard_view'),

    # 🩺 Dedicated Role-Based Medical Doctor Dashboard Routes
    path('<slug:slug>/doctor-dashboard/', views.doctor_dashboard_view, name='doctor_dashboard_view'),
    path('<slug:slug>/belmedicare/doctor-dashboard/', views.doctor_dashboard_view,
         name='belmedicare_doctor_dashboard_middleware_fallback'),
    path('<slug:slug>/doctor-lab-results/', views.doctor_lab_results_view, name='doctor_lab_results_view'),
    path('<slug:slug>/belmedicare/doctor-lab-results/', views.doctor_lab_results_view,
         name='belmedicare_doctor_lab_results_middleware_fallback'),
    path('<slug:slug>/doctor-radiography-results/', views.doctor_radiography_results_view,
         name='doctor_radiography_results_view'),
    path('<slug:slug>/belmedicare/doctor-radiography-results/', views.doctor_radiography_results_view,
         name='belmedicare_doctor_radiography_results_middleware_fallback'),

    path('<slug:slug>/doctor-inpatients/', views.doctor_inpatients_view, name='doctor_inpatients_view'),
    path('<slug:slug>/belmedicare/doctor-inpatients/', views.doctor_inpatients_view,
         name='belmedicare_doctor_inpatients_middleware_fallback'),
    path('<slug:slug>/inpatients/<int:admission_id>/', views.inpatient_treatment_detail_view,
         name='inpatient_treatment_detail_view'),

    path('<slug:slug>/doctor-pending-diagnostics/', views.doctor_pending_diagnostics_view,
         name='doctor_pending_diagnostics_view'),
    path('<slug:slug>/belmedicare/doctor-pending-diagnostics/', views.doctor_pending_diagnostics_view,
         name='belmedicare_doctor_pending_diagnostics_middleware_fallback'),

    # Place this entry inside your urlpatterns list in urls.py
    path('<slug:slug>/patients/<int:patient_id>/details/', views.patient_detail_view, name='patient_detail_view'),
    path('<slug:slug>/clinical-patients/', views.clinical_patients_directory_view,
         name='clinical_patients_directory_view'),
    path('<slug:slug>/clinical-patients/', views.clinical_patients_directory_view,
         name='clinical_patients_directory_view'),
    path('<slug:slug>/belmedicare/clinical-patients/', views.clinical_patients_directory_view,
         name='belmedicare_clinical_patients_middleware_fallback'),
    path('<slug:slug>/management-dashboard/', views.management_dashboard_view, name='management_dashboard_view'),
    path('<slug:slug>/belmedicare/management-dashboard/', views.management_dashboard_view,
         name='belmedicare_management_dashboard_middleware_fallback'),

    path('<slug:slug>/staff-roster/', views.staff_roster_attendance_view, name='staff_roster_attendance_view'),
    path('<slug:slug>/belmedicare/staff-roster/', views.staff_roster_attendance_view,
         name='belmedicare_staff_roster_middleware_fallback'),

    # ------ PATIENT RECORDS URLS ------#
    path('<slug:slug>/patient-records/', views.patient_records_view, name='patient_records_view'),
    path('<slug:slug>/belmedicare/patient-records/', views.patient_records_view,
         name='belmedicare_patient_records_middleware_fallback'),

    # ------ DUTY BOARD STEP 1B: DUTY & LOGIN LOG URLS ------#
    path('<slug:slug>/duty-attendance/', views.duty_attendance_board_view, name='duty_attendance_board_view'),
    path('<slug:slug>/belmedicare/duty-attendance/', views.duty_attendance_board_view,
         name='belmedicare_duty_attendance_middleware_fallback'),

]


