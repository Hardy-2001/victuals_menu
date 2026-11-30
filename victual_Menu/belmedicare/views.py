from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models import Sum
from datetime import timedelta

from django.apps import apps
from .models import (
    BelmedicareHospitalTenant,
    BelmedicareHospitalProfile,
    WebPortalCredential,
    ClinicalStaffProfile,
    PatientEMRProfile,
    DoctorAppointmentManifest,
    DoctorConsultationSuite,
    LaboratoryRadiologyManifest,
    InpatientWardAdmission,
    PharmacyDispensaryInventory,
    PatientBillingInvoice,
    NursingStationIntake,   # 🌟 Verified dynamic nurse data schemas included safely
    SecurityLogTerminal,
    DiagnosticTestCatalogMaster,
    DrugStockCatalogMaster,
    RadiographyCatalogMaster,
    WardBedCatalogMaster,
    HospitalBedUnit,
    HospitalShiftBroadcast,
    PatientPortalAccount,
    PatientHomeVitalLog,
    DoctorAIHealthAlert,
    DoctorPatientInstructionNote,
    StaffDutyRoster,
    StaffPortalLoginLog,
    InpatientVitalRoundLog,
    HMOProvider,
    HMOPlan,
    HMOTariffItem,
)


# =========================================================================
# 🔒 SHARED HELPER LAYER: AUTOMATICALLY COMPILES LIVE HMS COUNTER METRICS
# =========================================================================
def get_hospital_dashboard_context(request, slug=None):
    """🔒 HELPER: Dynamically calculates metrics to match the reference dashboard view metrics"""
    tenant_slug = slug if slug else 'belmedicare'

    # 🟢 IDENTITY MATCHING FIX: Prioritizes pulling the active record layer containing text entries
    active_tenant = get_object_or_404(BelmedicareHospitalTenant, slug_name=tenant_slug)

    # Safely checks for records containing your corporate string configs using the REAL model field 'hero_title'
    hospital_config = BelmedicareHospitalProfile.objects.filter(tenant_identity=active_tenant).exclude(
        hero_title="").first()
    if not hospital_config:
        hospital_config = get_object_or_404(BelmedicareHospitalProfile, tenant_identity=active_tenant)

    # 🕒 Core datetime definitions
    today = timezone.localtime(timezone.now()).date()

    # 📊 COUNTERS MODULE: Calculate numbers to populate dashboard matrix counters dynamically
    total_patients_count = PatientEMRProfile.objects.filter(profile=hospital_config).count()
    appointments_today_count = DoctorAppointmentManifest.objects.filter(profile=hospital_config,
                                                                        appointment_date=today).count()
    completed_reports_count = DoctorConsultationSuite.objects.filter(profile=hospital_config).count()

    # 💰 REVENUE CALCULATOR: Add up cleared receipts for today's transactions
    revenue_aggregate = PatientBillingInvoice.objects.filter(
        profile=hospital_config,
        invoice_state='paid',
        created_date__date=today
    ).aggregate(total_revenue=Sum('bill_total_amount'))['total_revenue'] or 0.00

    # 🚨 CRITICAL ALERTS COUNTER METRICS
    critical_lab_count = LaboratoryRadiologyManifest.objects.filter(profile=hospital_config, is_critical_alert=True,
                                                                    operational_state='completed').count()
    critical_inpatient_count = InpatientWardAdmission.objects.filter(profile=hospital_config, is_actively_occupied=True,
                                                                     ward_type_category='icu').count()
    low_stock_medications = PharmacyDispensaryInventory.objects.filter(profile=hospital_config,
                                                                       is_dispensed_cleared=False).count()

    # 🟢 ACTIVE USER RESOLVER: Looks up the linked Clinical Staff card using the logged-in portal session username
    logged_in_username = request.session.get('portal_auth_user')
    current_staff_card = None

    if logged_in_username:
        try:
            user_credential = WebPortalCredential.objects.get(profile=hospital_config,
                                                              portal_username=logged_in_username)
            current_staff_card = ClinicalStaffProfile.objects.filter(portal_account=user_credential).first()
        except WebPortalCredential.DoesNotExist:
            pass

    # 🟢 ACTIVE SESSION ROLE RESOLVER: Pulls the role string directly to guide layout restrictions
    current_session_role = request.session.get('portal_auth_role', 'admin')


    # 📢 UNIVERSAL SHIFT BROADCAST HANDLER & LIVE FEED LOADER
    if request.method == 'POST' and request.POST.get('comms_action') == 'send_broadcast':
        msg_body = (request.POST.get('broadcast_message_body') or '').strip()
        target_ch = (request.POST.get('broadcast_target_channel') or 'all').strip()
        if msg_body:
            sender_display = (
                current_staff_card.staff_full_name
                if current_staff_card and current_staff_card.staff_full_name
                else (logged_in_username or 'Hospital Staff')
            )
            role_display = (
                current_staff_card.get_staff_functional_role_display()
                if current_staff_card
                else current_session_role.replace('_', ' ').title()
            )
            HospitalShiftBroadcast.objects.create(
                profile=hospital_config,
                sender_name=sender_display,
                sender_role=role_display,
                target_channel=target_ch,
                message_body=msg_body
            )

    if request.method == 'POST' and request.POST.get('patient_direct_msg_action') == 'send_to_patient':
        from django.db.models import Q
        query_val = (request.POST.get('patient_lookup') or '').strip()
        msg_body = (request.POST.get('patient_message_text') or '').strip()
        if query_val and msg_body:
            target_patient = PatientEMRProfile.objects.filter(
                profile__tenant_identity=active_tenant
            ).filter(
                Q(folder_number__iexact=query_val) | Q(patient_full_name__icontains=query_val)
            ).first()
            if target_patient:
                DoctorPatientInstructionNote.objects.create(
                    profile=target_patient.profile,
                    patient=target_patient,
                    doctor=current_staff_card,
                    message_text=msg_body
                )
                stale_ids = list(
                    DoctorPatientInstructionNote.objects.filter(
                        patient=target_patient
                    ).order_by('-created_at').values_list('id', flat=True)[10:]
                )
                if stale_ids:
                    DoctorPatientInstructionNote.objects.filter(id__in=stale_ids).delete()

    # Auto-delete shift broadcasts older than 7 days (1 week)
    seven_days_ago = timezone.now() - timedelta(days=7)
    HospitalShiftBroadcast.objects.filter(
        profile=hospital_config,
        sent_at__lt=seven_days_ago
    ).delete()

    if current_session_role in ('admin', 'management'):
        weekly_broadcasts = list(HospitalShiftBroadcast.objects.filter(
            profile=hospital_config,
            sent_at__gte=seven_days_ago
        ))

    else:
        weekly_broadcasts = list(HospitalShiftBroadcast.objects.filter(
            profile=hospital_config,
            sent_at__gte=seven_days_ago,
            target_channel__in=['all', current_session_role]
        ))

    incoming_broadcasts = weekly_broadcasts[:5]

    current_staff_cred = WebPortalCredential.objects.filter(
        profile=hospital_config,
        portal_username=request.session.get('portal_auth_user')
    ).first()

    return {
        'active_tenant': active_tenant,
        'hospital_config': hospital_config,
        'current_staff_card': current_staff_card,
        'current_session_role': current_session_role,
        # 🧠 CRITICAL PASS: Makes role gating strings fully queryable inside HTML files!

        # Dashboard Counter Metrics
        'total_patients': total_patients_count,
        'appointments_today': appointments_today_count,
        'reports_generated': completed_reports_count,
        'todays_revenue': f"{revenue_aggregate:,.2f}",

        # Critical Incident Banner Alert Counters
        'critical_labs': critical_lab_count,
        'critical_inpatients': critical_inpatient_count,
        'low_stock_count': low_stock_medications,

        'incoming_broadcasts': incoming_broadcasts,
        'weekly_broadcasts': weekly_broadcasts,
        'current_staff_cred': current_staff_cred,

    }


# =========================================================================
# 🏥 MASTER CLINICAL & MANAGEMENT COCKPIT (MAIN DASHBOARD VIEW + LIVE DUTY KPIS)
# =========================================================================
def belmedicare_index_view(request, slug=None):
    """Renders master layout dashboard cockpit for Admin"""
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    role = request.session.get('portal_auth_role')
    if role == 'security':
        return redirect('security_log_view', slug=slug)
    if role == 'nurse':
        return redirect('nurse_dashboard_view', slug=slug)
    if role == 'laboratory':
        return redirect('lab_dashboard_view', slug=slug)
    if role == 'pharmacy':
        return redirect('pharmacy_dashboard_view', slug=slug)
    if role == 'front_desk':
        return redirect('reception_dashboard_view', slug=slug)
    if role == 'radiography':
        return redirect('radiography_dashboard_view', slug=slug)
    if role == 'doctor':
        return redirect('doctor_dashboard_view', slug=slug)
    if role == 'management':
        return redirect('management_dashboard_view', slug=slug)

    from datetime import datetime, time, timedelta
    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    now_local = timezone.localtime(timezone.now())
    today_date = now_local.date()
    now_time = now_local.time()

    # Diagnostic Results & Low-Stock Pharmacy Counts
    completed_manifest = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        operational_state='completed'
    )
    completed_scans_count = completed_manifest.filter(test_investigation_name__startswith='[RAD]').count()
    completed_labs_count = completed_manifest.exclude(test_investigation_name__startswith='[RAD]').count()
    low_stock_drugs_count = DrugStockCatalogMaster.objects.filter(
        profile=hospital_config,
        stock_quantity__lt=10
    ).count()

    # LIVE STAFF ROSTER & 30-MIN GRACE ATTENDANCE COUNTERS (TENANT-SCOPED)
    SHIFT_WINDOWS = {
        'day':       (time(8, 0),  time(17, 0)),
        'night':     (time(17, 0), time(8, 0)),
        'call24':    (time(8, 0),  time(8, 0)),
        'morning':   (time(7, 0),  time(14, 0)),
        'afternoon': (time(14, 0), time(22, 0)),
    }
    todays_rosters = list(
        StaffDutyRoster.objects.filter(profile=hospital_config, shift_date=today_date)
        .exclude(shift_type='off')
        .select_related('staff')
    )
    if now_time < time(9, 0):
        overnight_yest = list(
            StaffDutyRoster.objects.filter(
                profile=hospital_config,
                shift_date=today_date - timedelta(days=1),
                shift_type__in=('night', 'call24')
            ).select_related('staff')
        )
        todays_rosters = overnight_yest + todays_rosters

    on_duty_now_count = 0
    expected_today_count = len(todays_rosters)
    late_count = 0
    absent_count = 0

    for r in todays_rosters:
        def_s, def_e = SHIFT_WINDOWS.get(r.shift_type, SHIFT_WINDOWS['day'])
        s_start = r.custom_start_time or def_s
        s_end = r.custom_end_time or def_e
        crosses_mid = (s_end <= s_start)

        if crosses_mid:
            is_on_duty_window = (now_time >= s_start) or (now_time < s_end) if r.shift_date == today_date else (now_time < s_end)
        else:
            is_on_duty_window = (r.shift_date == today_date) and (s_start <= now_time < s_end)
        if is_on_duty_window:
            on_duty_now_count += 1

        start_dt = timezone.make_aware(datetime.combine(r.shift_date, s_start), timezone.get_current_timezone())
        end_date = r.shift_date + timedelta(days=1) if crosses_mid else r.shift_date
        end_dt = timezone.make_aware(datetime.combine(end_date, s_end), timezone.get_current_timezone())
        grace_dt = start_dt + timedelta(minutes=30)

        if r.clocked_in_at:
            if r.clocked_in_at > grace_dt:
                late_count += 1
        else:
            if now_local > end_dt:
                absent_count += 1
            elif now_local > grace_dt:
                late_count += 1

    # EXECUTIVE FINANCIAL & DEPARTMENTAL METRICS
    paid_invoices = PatientBillingInvoice.objects.filter(
        profile=hospital_config,
        invoice_state='paid'
    )
    total_rev_sum = paid_invoices.aggregate(total=Sum('bill_total_amount'))['total'] or 0.00
    monthly_rev_sum = paid_invoices.filter(
        created_date__year=now_local.year,
        created_date__month=now_local.month
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    unpaid_debt_sum = PatientBillingInvoice.objects.filter(
        profile=hospital_config,
        invoice_state='unpaid'
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    lab_income_sum = paid_invoices.filter(
        invoice_description__startswith='Lab:'
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    scan_income_sum = paid_invoices.filter(
        invoice_description__startswith='Radiography:'
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    pharmacy_income_sum = paid_invoices.filter(
        invoice_description__startswith='Pharmacy:'
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    # Security Desk Fuel & Facility Spend (Today + This Month)
    security_qs = SecurityLogTerminal.objects.filter(profile=hospital_config)
    security_today_spend = security_qs.filter(
        recorded_at__date=today_date
    ).aggregate(total=Sum('log_expense_amount'))['total'] or 0.00

    security_monthly_spend = security_qs.filter(
        recorded_at__year=now_local.year,
        recorded_at__month=now_local.month
    ).aggregate(total=Sum('log_expense_amount'))['total'] or 0.00

    context.update({
        'completed_labs_count': completed_labs_count,
        'completed_scans_count': completed_scans_count,
        'low_stock_drugs_count': low_stock_drugs_count,
        'on_duty_now_count': on_duty_now_count,
        'expected_today_count': expected_today_count,
        'late_count': late_count,
        'absent_count': absent_count,
        'total_revenue_all_time': f"{total_rev_sum:,.0f}",
        'monthly_revenue': f"{monthly_rev_sum:,.0f}",
        'unpaid_debt_total': f"{unpaid_debt_sum:,.0f}",
        'lab_income_total': f"{lab_income_sum:,.0f}",
        'scan_income_total': f"{scan_income_sum:,.0f}",
        'pharmacy_income_total': f"{pharmacy_income_sum:,.0f}",
        'security_today_spend': f"{security_today_spend:,.0f}",
        'security_monthly_spend': f"{security_monthly_spend:,.0f}",
        'bed_occupancy_total': InpatientWardAdmission.objects.filter(
            profile=hospital_config,
            is_actively_occupied=True
        ).count(),
        'active_inpatients_count': InpatientWardAdmission.objects.filter(
            profile=hospital_config,
            is_actively_occupied=True
        ).count(),

        'doctors_list': ClinicalStaffProfile.objects.filter(
            profile=hospital_config,
            staff_functional_role='doctor'
        ),
        'all_staff_list': ClinicalStaffProfile.objects.filter(profile=hospital_config),
    })

    return render(request, 'belmedicare/index.html', context)



# =========================================================================
# 👑 HOSPITAL MANAGEMENT EXECUTIVE DASHBOARD VIEW (WITH LIVE ROSTER KPIS)
# =========================================================================
def management_dashboard_view(request, slug=None):
    """Executive financial & operational cockpit exclusively for Hospital Management"""
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') != 'management':
        return redirect('belmedicare_login_portal_view', slug=slug)

    from datetime import datetime, time, timedelta
    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    now_local = timezone.localtime(timezone.now())
    today_date = now_local.date()
    now_time = now_local.time()

    # Clinical & Inventory Alerts
    completed_manifest = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        operational_state='completed'
    )
    completed_scans_count = completed_manifest.filter(test_investigation_name__startswith='[RAD]').count()
    completed_labs_count = completed_manifest.exclude(test_investigation_name__startswith='[RAD]').count()
    low_stock_drugs_count = DrugStockCatalogMaster.objects.filter(
        profile=hospital_config,
        stock_quantity__lt=10
    ).count()

    # LIVE STAFF ROSTER & 30-MIN GRACE ATTENDANCE COUNTERS
    SHIFT_WINDOWS = {
        'day':       (time(8, 0),  time(17, 0)),
        'night':     (time(17, 0), time(8, 0)),
        'call24':    (time(8, 0),  time(8, 0)),
        'morning':   (time(7, 0),  time(14, 0)),
        'afternoon': (time(14, 0), time(22, 0)),
    }
    todays_rosters = list(
        StaffDutyRoster.objects.filter(profile=hospital_config, shift_date=today_date)
        .exclude(shift_type='off')
        .select_related('staff')
    )
    if now_time < time(9, 0):
        overnight_yest = list(
            StaffDutyRoster.objects.filter(
                profile=hospital_config,
                shift_date=today_date - timedelta(days=1),
                shift_type__in=('night', 'call24')
            ).select_related('staff')
        )
        todays_rosters = overnight_yest + todays_rosters

    on_duty_now_count = 0
    expected_today_count = len(todays_rosters)
    late_count = 0
    absent_count = 0

    for r in todays_rosters:
        def_s, def_e = SHIFT_WINDOWS.get(r.shift_type, SHIFT_WINDOWS['day'])
        s_start = r.custom_start_time or def_s
        s_end = r.custom_end_time or def_e
        crosses_mid = (s_end <= s_start)

        if crosses_mid:
            is_on_duty_window = (now_time >= s_start) or (now_time < s_end) if r.shift_date == today_date else (now_time < s_end)
        else:
            is_on_duty_window = (r.shift_date == today_date) and (s_start <= now_time < s_end)
        if is_on_duty_window:
            on_duty_now_count += 1

        start_dt = timezone.make_aware(datetime.combine(r.shift_date, s_start), timezone.get_current_timezone())
        end_date = r.shift_date + timedelta(days=1) if crosses_mid else r.shift_date
        end_dt = timezone.make_aware(datetime.combine(end_date, s_end), timezone.get_current_timezone())
        grace_dt = start_dt + timedelta(minutes=30)

        if r.clocked_in_at:
            if r.clocked_in_at > grace_dt:
                late_count += 1
        else:
            if now_local > end_dt:
                absent_count += 1
            elif now_local > grace_dt:
                late_count += 1

    # EXECUTIVE FINANCIAL & DEPARTMENTAL METRICS
    paid_invoices = PatientBillingInvoice.objects.filter(
        profile=hospital_config,
        invoice_state='paid'
    )
    total_rev_sum = paid_invoices.aggregate(total=Sum('bill_total_amount'))['total'] or 0.00
    monthly_rev_sum = paid_invoices.filter(
        created_date__year=now_local.year,
        created_date__month=now_local.month
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    unpaid_debt_sum = PatientBillingInvoice.objects.filter(
        profile=hospital_config,
        invoice_state='unpaid'
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    lab_income_sum = paid_invoices.filter(
        invoice_description__startswith='Lab:'
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    scan_income_sum = paid_invoices.filter(
        invoice_description__startswith='Radiography:'
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    pharmacy_income_sum = paid_invoices.filter(
        invoice_description__startswith='Pharmacy:'
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    # Security Spend (Daily + Monthly)
    security_qs = SecurityLogTerminal.objects.filter(profile=hospital_config)
    security_today_spend = security_qs.filter(
        recorded_at__date=today_date
    ).aggregate(total=Sum('log_expense_amount'))['total'] or 0.00

    security_monthly_spend = security_qs.filter(
        recorded_at__year=now_local.year,
        recorded_at__month=now_local.month
    ).aggregate(total=Sum('log_expense_amount'))['total'] or 0.00

    context.update({
        'completed_labs_count': completed_labs_count,
        'completed_scans_count': completed_scans_count,
        'low_stock_drugs_count': low_stock_drugs_count,
        'on_duty_now_count': on_duty_now_count,
        'expected_today_count': expected_today_count,
        'late_count': late_count,
        'absent_count': absent_count,
        'total_revenue_all_time': f"{total_rev_sum:,.0f}",
        'monthly_revenue': f"{monthly_rev_sum:,.0f}",
        'unpaid_debt_total': f"{unpaid_debt_sum:,.0f}",
        'lab_income_total': f"{lab_income_sum:,.0f}",
        'scan_income_total': f"{scan_income_sum:,.0f}",
        'pharmacy_income_total': f"{pharmacy_income_sum:,.0f}",
        'security_today_spend': f"{security_today_spend:,.0f}",
        'security_monthly_spend': f"{security_monthly_spend:,.0f}",
        'active_inpatients_count': InpatientWardAdmission.objects.filter(
            profile=hospital_config,
            is_actively_occupied=True
        ).count(),

        'doctors_list': ClinicalStaffProfile.objects.filter(
            profile=hospital_config,
            staff_functional_role='doctor'
        ),
        'all_staff_list': ClinicalStaffProfile.objects.filter(profile=hospital_config),
    })

    return render(request, 'belmedicare/management_dashboard.html', context)

# =========================================================================
# 🧪 NEW: DEDICATED LABORATORY ACCOUNT HUB MAIN COCKPIT VIEW CONTROLLER
# =========================================================================
def lab_dashboard_view(request, slug=None):
    """📊 LABORATORY COCKPIT VIEW: Compiles strictly Laboratory pathology metrics and real revenue"""
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') != 'laboratory':
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    now_local = timezone.localtime(timezone.now())
    today_date = now_local.date()

    # Strictly Laboratory orders (exclude [RAD] Radiography scans)
    lab_manifest = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config
    ).exclude(test_investigation_name__startswith='[RAD]')

    daily_lab_manifest = lab_manifest.filter(logged_at__date=today_date)
    daily_orders_count = daily_lab_manifest.count()
    pending_count = lab_manifest.filter(operational_state__in=['pending', 'processing']).count()
    ready_count = daily_lab_manifest.filter(operational_state='completed').count()

    monthly_lab_manifest = lab_manifest.filter(
        logged_at__year=now_local.year,
        logged_at__month=now_local.month
    )
    monthly_orders_count = monthly_lab_manifest.count()

    # Real Laboratory Billed Revenue from PatientBillingInvoice
    lab_invoices = PatientBillingInvoice.objects.filter(
        profile=hospital_config,
        invoice_description__startswith='Lab:'
    )
    daily_income_sum = lab_invoices.filter(
        created_date__date=today_date
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    monthly_cost_sum = lab_invoices.filter(
        created_date__year=now_local.year,
        created_date__month=now_local.month
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    context.update({
        'daily_orders_count': daily_orders_count,
        'pending_tests_count': pending_count,
        'ready_results_count': ready_count,
        'daily_income_total': f"{daily_income_sum:,.0f}",
        'monthly_orders_count': monthly_orders_count,
        'monthly_total_cost': f"{monthly_cost_sum:,.0f}",
    })

    return render(request, 'belmedicare/lab_dashboard.html', context)



# =========================================================================
# 💊 DEDICATED PHARMACY ACCOUNT HUB MAIN COCKPIT VIEW CONTROLLER
# =========================================================================
def pharmacy_dashboard_view(request, slug=None):
    """📊 PHARMACY COCKPIT VIEW: Daily/monthly pharmacy revenue, dispensing queue & low-stock alerts"""
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') != 'pharmacy':
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    now_local = timezone.localtime(timezone.now())
    today_date = now_local.date()

    # 1. Daily Prescriptions & Pending Dispensing Queue
    daily_items = PharmacyDispensaryInventory.objects.filter(
        profile=hospital_config,
        issued_at__date=today_date
    )
    unique_daily_drugs = set(
        (x.consultation_id, (x.medication_brand_name or "").split()[0].lower())
        for x in daily_items if x.medication_brand_name
    )
    daily_prescriptions_count = len(unique_daily_drugs)

    pending_items = PharmacyDispensaryInventory.objects.filter(
        profile=hospital_config,
        is_dispensed_cleared=False
    )
    unique_pending_drugs = set(
        (x.consultation_id, (x.medication_brand_name or "").split()[0].lower())
        for x in pending_items if x.medication_brand_name
    )
    pending_dispensing_count = len(unique_pending_drugs)

    # 2. Exact Daily Sales & Monthly Income from Pharmacy Invoices
    pharm_invoices = PatientBillingInvoice.objects.filter(
        profile=hospital_config,
        invoice_description__startswith='Pharmacy:'
    )
    daily_sales_sum = pharm_invoices.filter(
        created_date__date=today_date
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    monthly_income_sum = pharm_invoices.filter(
        created_date__year=now_local.year,
        created_date__month=now_local.month
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    # 3. Low Stock Drugs List (< 10 units) for Interactive Red Alert Modal
    low_stock_drugs_list = list(
        DrugStockCatalogMaster.objects.filter(
            profile=hospital_config,
            stock_quantity__lt=10
        ).order_by('stock_quantity', 'drug_name')
    )

    context.update({
        'daily_prescriptions_count': daily_prescriptions_count,
        'pending_dispensing_count': pending_dispensing_count,
        'daily_pharmacy_sales': f"{daily_sales_sum:,.0f}",
        'monthly_pharmacy_income': f"{monthly_income_sum:,.0f}",
        'low_stock_drugs_count': len(low_stock_drugs_list),
        'low_stock_drugs_list': low_stock_drugs_list,
    })

    return render(request, 'belmedicare/pharmacy_dashboard.html', context)


def reception_dashboard_view(request, slug=None):
    """📊 RECEPTION COCKPIT VIEW: Tracks patient profiles, daily collections, and pending nursing vitals queue"""
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') != 'front_desk':
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    today_date = timezone.localtime(timezone.now()).date()

    # 1. Total Patient Profiles
    total_registered_patients = PatientEMRProfile.objects.filter(profile=hospital_config).count()

    # 2. Amount Collected Today (Cleared cashier receipts today)
    todays_collected_sum = PatientBillingInvoice.objects.filter(
        profile=hospital_config,
        invoice_state='paid',
        created_date__date=today_date
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    # 3. Waiting for Vitals (Newly registered patients awaiting nursing triage vitals)
    patients_with_vitals = NursingStationIntake.objects.filter(
        profile=hospital_config
    ).values_list('patient_id', flat=True).distinct()

    waiting_for_vitals_count = PatientEMRProfile.objects.filter(
        profile=hospital_config
    ).exclude(id__in=patients_with_vitals).count()

    # Quick lists for overview & message center
    recent_patients = PatientEMRProfile.objects.filter(profile=hospital_config).order_by('-id')[:6]
    incoming_broadcasts = []

    context.update({
        'total_registered_patients': total_registered_patients,
        'todays_collected_total': f"{todays_collected_sum:,.0f}",
        'waiting_for_vitals_count': waiting_for_vitals_count,
        'recent_patients': recent_patients,
        'incoming_broadcasts': incoming_broadcasts,
    })

    return render(request, 'belmedicare/reception_dashboard.html', context)

# =========================================================================
# 🩺 DEDICATED MEDICAL DOCTOR COCKPIT DASHBOARD VIEW CONTROLLER
# =========================================================================
def doctor_dashboard_view(request, slug=None):
    """📊 DOCTOR COCKPIT VIEW: Dedicated clinical workspace metrics, today's appointments & broadcast feed"""
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') != 'doctor':
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    current_doctor = context.get('current_staff_card')
    today_date = timezone.localtime(timezone.now()).date()

    todays_appts_qs = DoctorAppointmentManifest.objects.filter(
        profile=hospital_config,
        appointment_date=today_date
    ).exclude(appointment_status='cancelled').select_related('patient', 'assigned_clinician').order_by('time_slot_hour')

    if current_doctor:
        todays_appts_qs = todays_appts_qs.filter(assigned_clinician=current_doctor)

    my_appointments_today_count = todays_appts_qs.count()

    my_consults_qs = DoctorConsultationSuite.objects.filter(profile=hospital_config)
    if current_doctor:
        my_consults_qs = my_consults_qs.filter(doctor=current_doctor)
    my_consultations_count = my_consults_qs.count()

    pending_diagnostics_count = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        operational_state__in=['pending', 'processing']
    ).count()

    active_inpatients_count = InpatientWardAdmission.objects.filter(
        profile=hospital_config,
        is_actively_occupied=True
    ).count()

    # 5. Unreviewed Completed Laboratory-Only Results (Strictly Excluding [RAD] Radiography Scans)
    completed_lab_sessions = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        operational_state='completed',
        is_critical_alert=False
    ).exclude(
        test_investigation_name__startswith='[RAD]'
    ).select_related('consultation__patient', 'processed_by').order_by('-logged_at')[:20]

    completed_labs_count = completed_lab_sessions.count()

    # 6. Unreviewed Completed Radiography & Scan Results ([RAD] prefix)
    completed_rads_count = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        operational_state='completed',
        is_critical_alert=False,
        test_investigation_name__startswith='[RAD]'
    ).count()

    # 🤖 GROQ AI EARLY-WARNING ALERTS FOR THIS DOCTOR
    ack_alert_id = request.GET.get('ack_ai_alert')
    if ack_alert_id and ack_alert_id.isdigit():
        DoctorAIHealthAlert.objects.filter(
            id=int(ack_alert_id), profile=hospital_config
        ).update(is_acknowledged=True)
        return redirect('doctor_dashboard_view', slug=slug)

    from urllib.parse import quote
    ai_alerts_qs = DoctorAIHealthAlert.objects.filter(
        profile=hospital_config,
        is_acknowledged=False
    ).select_related('patient', 'doctor').order_by('-created_at')

    if current_doctor:
        ai_alerts_qs = ai_alerts_qs.filter(doctor=current_doctor)

    ai_alerts_list = list(ai_alerts_qs[:10])
    doc_wa_digits = _normalize_ng_whatsapp_phone(current_doctor.staff_phone if current_doctor else "")
    for al in ai_alerts_list:
        pt_wa_digits = _normalize_ng_whatsapp_phone(al.patient.patient_phone)
        msg_for_patient = quote(
            f"Hello {al.patient.patient_full_name}, this is Dr. {current_doctor.staff_full_name if current_doctor else 'your Doctor'} "
            f"from {hospital_config.hero_title}. I reviewed your recent home health readings and would like to check in with you."
        )
        msg_for_doctor_self = quote(
            f"🚨 {hospital_config.hero_title} AI Alert — {al.patient.patient_full_name} ({al.patient.folder_number}): {al.ai_summary_text}"
        )

        al.patient_whatsapp_url = f"https://wa.me{pt_wa_digits}?text={msg_for_patient}" if pt_wa_digits else ""
        al.doctor_whatsapp_url = f"https://wa.me{doc_wa_digits}?text={msg_for_doctor_self}" if doc_wa_digits else ""

    context.update({
        'my_appointments_today': todays_appts_qs,
        'my_appointments_today_count': my_appointments_today_count,
        'my_consultations_count': my_consultations_count,
        'pending_diagnostics_count': pending_diagnostics_count,
        'active_inpatients_count': active_inpatients_count,
        'completed_lab_sessions': completed_lab_sessions,
        'completed_labs_count': completed_labs_count,
        'completed_rads_count': completed_rads_count,
        'incoming_broadcasts': [],
        'ai_alerts_list': ai_alerts_list,
        'ai_alerts_count': len(ai_alerts_list),

    })

    return render(request, 'belmedicare/doctor_dashboard.html', context)


# =========================================================================
# 🧪 DEDICATED DOCTOR & PATIENT LABORATORY DIAGNOSTIC RESULTS PAGE VIEW
# =========================================================================
def doctor_lab_results_view(request, slug=None):
    """Full-screen Laboratory Diagnostic Results viewer & printer for Medical Doctors"""
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') not in ('doctor', 'nurse', 'laboratory', 'admin', 'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)


    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    today_date = timezone.localtime(timezone.now()).date()

    mark_id = request.GET.get('mark_reviewed')
    if mark_id and mark_id.isdigit():
        LaboratoryRadiologyManifest.objects.filter(
            id=int(mark_id), profile=hospital_config
        ).update(is_critical_alert=True)
        from django.http import JsonResponse
        return JsonResponse({'status': 'ok'})

    lab_results_qs = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        operational_state='completed'
    ).exclude(
        test_investigation_name__startswith='[RAD]'
    ).select_related('consultation__patient', 'processed_by').order_by('-logged_at')

    unread_qs = lab_results_qs.filter(is_critical_alert=False)
    history_qs = lab_results_qs.filter(is_critical_alert=True)

    context.update({
        'lab_results_list': lab_results_qs,
        'unread_lab_count': unread_qs.count(),
        'todays_lab_count': unread_qs.filter(logged_at__date=today_date).count(),
        'history_lab_count': history_qs.count(),
        'today_date': today_date,
    })

    return render(request, 'belmedicare/doctor_lab_results.html', context)


def doctor_radiography_results_view(request, slug=None):
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') not in ('doctor', 'nurse',
                                                                                                    'radiography',
                                                                                                    'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)


    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    today_date = timezone.localtime(timezone.now()).date()

    mark_id = request.GET.get('mark_reviewed')
    if mark_id and mark_id.isdigit():
        LaboratoryRadiologyManifest.objects.filter(
            id=int(mark_id), profile=hospital_config
        ).update(is_critical_alert=True)
        from django.http import JsonResponse
        return JsonResponse({'status': 'ok'})

    rad_results_qs = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        operational_state='completed',
        test_investigation_name__startswith='[RAD]'
    ).select_related('consultation__patient', 'processed_by').order_by('-logged_at')

    for item in rad_results_qs:
        item.clean_scan_name = item.test_investigation_name.replace('[RAD]', '').strip()

    unread_qs = rad_results_qs.filter(is_critical_alert=False)
    history_qs = rad_results_qs.filter(is_critical_alert=True)

    context.update({
        'rad_results_list': rad_results_qs,
        'unread_rad_count': unread_qs.count(),
        'todays_rad_count': unread_qs.filter(logged_at__date=today_date).count(),
        'history_rad_count': history_qs.count(),
        'today_date': today_date,
    })

    return render(request, 'belmedicare/doctor_radiography_results.html', context)

def doctor_pending_diagnostics_view(request, slug=None):
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') != 'doctor':
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    pending_qs = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        operational_state='pending'
    ).select_related('consultation__patient', 'consultation__doctor').order_by('-logged_at')

    pending_list = []
    lab_pending_count = 0
    rad_pending_count = 0

    for item in pending_qs:
        raw_name = item.test_investigation_name or ''
        is_rad = raw_name.startswith('[RAD]')
        item.department_label = 'Radiography & Imaging' if is_rad else 'Laboratory Pathology'
        item.clean_order_name = raw_name.replace('[RAD]', '').strip()
        item.is_radiography = is_rad
        if is_rad:
            rad_pending_count += 1
        else:
            lab_pending_count += 1
        pending_list.append(item)

    context.update({
        'pending_diagnostics_list': pending_list,
        'pending_total_count': len(pending_list),
        'lab_pending_count': lab_pending_count,
        'rad_pending_count': rad_pending_count,
    })
    return render(request, 'belmedicare/doctor_pending_diagnostics.html', context)

def doctor_inpatients_view(request, slug=None):
    """🏥 VISUAL INPATIENT ROOM & BED WORKSPACE: Doctor, Nurse, Admin & Management"""
    if not slug:
        slug = 'belmedicare'

    role = request.session.get('portal_auth_role')
    if 'portal_auth_user' not in request.session or role not in ('doctor', 'nurse', 'admin', 'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    now_dt = timezone.now()

    def resolve_admission_rate(adm_item):
        if adm_item.bed_unit and float(adm_item.bed_unit.daily_rate or 0) > 0:
            return float(adm_item.bed_unit.daily_rate)
        rate = float(adm_item.daily_rate_snapshot or 0)
        if rate <= 0 and adm_item.ward_catalog:
            rate = float(adm_item.ward_catalog.daily_bed_rate or 0)
        return rate

    if request.method == 'POST':
        action_type = (request.POST.get('action_type') or '').strip()

        # 1. ADMIT PATIENT TO SELECTED PHYSICAL BED
        if action_type == 'admit_patient':
            patient_id = request.POST.get('patient_id')
            bed_id = request.POST.get('bed_unit_id')
            doctor_id = request.POST.get('attending_doctor_id')
            adm_reason = (request.POST.get('admission_reason') or '').strip() or 'Inpatient clinical observation & care'
            adm_notes = (request.POST.get('admission_notes') or '').strip()

            patient_obj = PatientEMRProfile.objects.filter(id=patient_id, profile=hospital_config).first()
            bed_obj = HospitalBedUnit.objects.filter(id=bed_id, profile=hospital_config, is_active=True).first()
            doctor_obj = ClinicalStaffProfile.objects.filter(
                id=doctor_id, profile=hospital_config, staff_functional_role='doctor'
            ).first() or context.get('current_staff_card') or ClinicalStaffProfile.objects.filter(
                profile=hospital_config, staff_functional_role='doctor'
            ).first()

            if patient_obj and bed_obj and not bed_obj.is_occupied and doctor_obj:
                full_notes = adm_reason + (f"\n[Notes]: {adm_notes}" if adm_notes else "")
                cat_map = {
                    'ICU': 'icu',
                    'Private Ward': 'private',
                }
                InpatientWardAdmission.objects.create(
                    profile=hospital_config,
                    patient=patient_obj,
                    admitting_clinician=doctor_obj,
                    ward_type_category=cat_map.get(bed_obj.ward_name, 'general'),
                    bed_unit=bed_obj,
                    daily_rate_snapshot=bed_obj.daily_rate,
                    assigned_bed_number=f"{bed_obj.ward_name} • Room {bed_obj.room_number} • {bed_obj.bed_code}",
                    clinical_admission_reason=full_notes,
                    is_actively_occupied=True,
                )
            return redirect('doctor_inpatients_view', slug=slug)

        # 2. TRANSFER PATIENT TO ANOTHER AVAILABLE BED
        elif action_type == 'transfer_bed':
            adm_id = request.POST.get('admission_id')
            new_bed_id = request.POST.get('new_bed_unit_id')
            adm_obj = InpatientWardAdmission.objects.filter(
                id=adm_id, profile=hospital_config, is_actively_occupied=True
            ).first()
            new_bed = HospitalBedUnit.objects.filter(id=new_bed_id, profile=hospital_config, is_active=True).first()
            if adm_obj and new_bed and not new_bed.is_occupied:
                old_label = adm_obj.assigned_bed_number
                adm_obj.bed_unit = new_bed
                adm_obj.daily_rate_snapshot = new_bed.daily_rate
                adm_obj.assigned_bed_number = f"{new_bed.ward_name} • Room {new_bed.room_number} • {new_bed.bed_code}"
                adm_obj.clinical_admission_reason += f"\n[Bed Transfer]: Moved from {old_label} to {adm_obj.assigned_bed_number}"
                adm_obj.save()
            return redirect('doctor_inpatients_view', slug=slug)

        # 3. ADD WARD / NURSING ROUND NOTES
        elif action_type == 'add_ward_note':
            adm_id = request.POST.get('admission_id')
            note_txt = (request.POST.get('ward_note_text') or '').strip()
            adm_obj = InpatientWardAdmission.objects.filter(
                id=adm_id, profile=hospital_config, is_actively_occupied=True
            ).first()
            if adm_obj and note_txt:
                author = context['current_staff_card'].staff_full_name if context.get('current_staff_card') else request.session.get('portal_auth_user', 'Staff')
                stamp = timezone.localtime(now_dt).strftime('%d %b %H:%M')
                adm_obj.clinical_admission_reason = (adm_obj.clinical_admission_reason or '') + f"\n[{stamp} • {author}]: {note_txt}"
                adm_obj.save(update_fields=['clinical_admission_reason'])
            return redirect('doctor_inpatients_view', slug=slug)

        # 4. DISCHARGE PATIENT -> CALCULATE STAY & DISPATCH BILL TO RECEPTION BILLING DESK
        elif action_type == 'discharge_inpatient':
            adm_id = request.POST.get('admission_id')
            discharge_note = (request.POST.get('discharge_summary_note') or '').strip()
            adm_obj = InpatientWardAdmission.objects.filter(
                id=adm_id, profile=hospital_config, is_actively_occupied=True
            ).select_related('patient', 'bed_unit', 'ward_catalog').first()

            if adm_obj:
                adm_obj.is_actively_occupied = False
                adm_obj.discharged_at = now_dt
                if discharge_note:
                    adm_obj.clinical_admission_reason = (adm_obj.clinical_admission_reason or '') + f"\n[Discharge Note]: {discharge_note}"
                adm_obj.save()

                delta = now_dt - adm_obj.admitted_at
                days_stayed = max(1, delta.days + (1 if delta.seconds > 3600 else 0))
                daily_rate = resolve_admission_rate(adm_obj)
                total_stay_bill = days_stayed * daily_rate
                ward_title = adm_obj.bed_unit.ward_name if adm_obj.bed_unit else (
                    adm_obj.ward_catalog.ward_name if adm_obj.ward_catalog else adm_obj.get_ward_type_category_display()
                )
                bed_label = adm_obj.bed_unit.bed_code if adm_obj.bed_unit else adm_obj.assigned_bed_number

                if adm_obj.patient:
                    _create_smart_patient_invoice(
                        hospital_config,
                        adm_obj.patient,
                        f"Ward & Emergency: {ward_title} ({bed_label}) • {days_stayed} Day(s) @ ₦{daily_rate:,.0f}/day - ₦{total_stay_bill:,.0f}",
                        total_stay_bill,
                        service_lookup_names=[ward_title]
                    )

            return redirect('doctor_inpatients_view', slug=slug)

    all_beds = list(HospitalBedUnit.objects.filter(profile=hospital_config, is_active=True).order_by('ward_name', 'room_number', 'bed_code'))

    # Group physical beds by Ward -> Room for the visual grid
    ward_groups_map = {}
    available_beds_list = []
    occupied_count = 0

    for b in all_beds:
        adm = b.active_admission
        b.live_adm = adm
        if adm:
            occupied_count += 1
            delta = now_dt - adm.admitted_at
            days_stayed = max(1, delta.days + (1 if delta.seconds > 3600 else 0))
            rate = resolve_admission_rate(adm)
            b.days_stayed = days_stayed
            b.accrued_bill = days_stayed * rate
            triage = NursingStationIntake.objects.filter(profile=hospital_config, patient=adm.patient).order_by('-recorded_at').first()
            b.latest_bp = triage.blood_pressure if (triage and triage.blood_pressure) else '--/--'
            b.latest_temp = f"{triage.body_temperature_celsius}°C" if (triage and triage.body_temperature_celsius) else '--'
        else:
            available_beds_list.append(b)
            b.days_stayed = 0
            b.accrued_bill = 0
            b.latest_bp = '--/--'
            b.latest_temp = '--'

        w_key = b.ward_name
        r_key = f"Room {b.room_number}"
        ward_groups_map.setdefault(w_key, {}).setdefault(r_key, []).append(b)

    ward_sections = []
    for w_name, rooms_dict in ward_groups_map.items():
        ward_sections.append({
            'ward_name': w_name,
            'rooms': [{'room_label': r_lbl, 'beds': r_beds} for r_lbl, r_beds in rooms_dict.items()]
        })

    # Active patients already admitted (exclude from Admit dropdown so same patient isn't admitted twice simultaneously)
    active_patient_ids = set(
        InpatientWardAdmission.objects.filter(profile=hospital_config, is_actively_occupied=True).values_list('patient_id', flat=True)
    )
    eligible_patients = PatientEMRProfile.objects.filter(profile=hospital_config).exclude(id__in=active_patient_ids).order_by('patient_full_name')
    doctors_list = ClinicalStaffProfile.objects.filter(profile=hospital_config, staff_functional_role='doctor').order_by('staff_full_name')

    context.update({
        'ward_sections': ward_sections,
        'distinct_wards': list(ward_groups_map.keys()),
        'total_beds_count': len(all_beds),
        'available_beds_count': len(available_beds_list),
        'occupied_beds_count': occupied_count,
        'available_beds_list': available_beds_list,
        'eligible_patients': eligible_patients,
        'doctors_list': doctors_list,
    })
    return render(request, 'belmedicare/doctor_inpatients.html', context)

def inpatient_treatment_detail_view(request, slug=None, admission_id=None):
    """📈 INPATIENT TREATMENT & VITALS TELEMETRY CHART (Doctor, Nurse, Admin & Management)"""
    if not slug:
        slug = 'belmedicare'
    role = request.session.get('portal_auth_role')
    if 'portal_auth_user' not in request.session or role not in ('doctor', 'nurse', 'admin', 'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    adm_obj = get_object_or_404(
        InpatientWardAdmission.objects.select_related('patient', 'admitting_clinician', 'bed_unit', 'ward_catalog'),
        id=admission_id,
        profile=hospital_config
    )
    now_dt = timezone.now()

    def resolve_admission_rate(item):
        if item.bed_unit and float(item.bed_unit.daily_rate or 0) > 0:
            return float(item.bed_unit.daily_rate)
        rate = float(item.daily_rate_snapshot or 0)
        if rate <= 0 and item.ward_catalog:
            rate = float(item.ward_catalog.daily_bed_rate or 0)
        return rate

    if request.method == 'POST':
        action_type = (request.POST.get('action_type') or '').strip()

        # 1. RECORD NEW WARD ROUND VITALS
        if action_type == 'log_inpatient_vitals':
            def _to_f(v):
                try:
                    return float(v) if v else None
                except ValueError:
                    return None

            def _to_i(v):
                try:
                    return int(float(v)) if v else None
                except ValueError:
                    return None

            temp_v = _to_f((request.POST.get('temperature_c') or '').strip())
            bp_raw = (request.POST.get('blood_pressure') or '').strip()
            sys_v, dia_v = None, None
            if '/' in bp_raw:
                parts = bp_raw.split('/', 1)
                sys_v = _to_i(parts[0].strip())
                dia_v = _to_i(parts[1].strip())
            pulse_v = _to_i((request.POST.get('pulse_bpm') or '').strip())
            spo2_v = _to_i((request.POST.get('spo2_pct') or '').strip())
            sugar_v = _to_f((request.POST.get('blood_sugar_mgdl') or '').strip())
            resp_v = _to_i((request.POST.get('respiratory_rate') or '').strip())
            pain_v = _to_i((request.POST.get('pain_level') or '').strip())
            weight_v = _to_f((request.POST.get('weight_kg') or '').strip())
            note_v = (request.POST.get('round_note') or '').strip() or None

            staff_name = (
                context['current_staff_card'].staff_full_name
                if context.get('current_staff_card')
                else request.session.get('portal_auth_user', 'Clinical Staff')
            )

            if any(x is not None for x in (temp_v, sys_v, dia_v, pulse_v, spo2_v, sugar_v, resp_v, pain_v, weight_v)) or note_v:
                InpatientVitalRoundLog.objects.create(
                    profile=hospital_config,
                    admission=adm_obj,
                    recorded_by=staff_name,
                    temperature_c=temp_v,
                    systolic_bp=sys_v,
                    diastolic_bp=dia_v,
                    pulse_bpm=pulse_v,
                    spo2_pct=spo2_v,
                    blood_sugar_mgdl=sugar_v,
                    respiratory_rate=resp_v,
                    pain_level=pain_v,
                    weight_kg=weight_v,
                    round_note=note_v,
                )
            return redirect('inpatient_treatment_detail_view', slug=slug, admission_id=adm_obj.id)

        # 2. ADD WARD ROUND NOTE (POPUP)
        elif action_type == 'add_ward_note':
            note_txt = (request.POST.get('ward_note_text') or '').strip()
            if note_txt:
                author = (
                    context['current_staff_card'].staff_full_name
                    if context.get('current_staff_card')
                    else request.session.get('portal_auth_user', 'Staff')
                )
                stamp = timezone.localtime(now_dt).strftime('%d %b %Y %H:%M')
                adm_obj.clinical_admission_reason = (adm_obj.clinical_admission_reason or '') + f"\n[{stamp} • {author}]: {note_txt}"
                adm_obj.save(update_fields=['clinical_admission_reason'])
            return redirect('inpatient_treatment_detail_view', slug=slug, admission_id=adm_obj.id)

        # 3. TRANSFER BED
        elif action_type == 'transfer_bed':
            new_bed_id = request.POST.get('new_bed_unit_id')
            new_bed = HospitalBedUnit.objects.filter(id=new_bed_id, profile=hospital_config, is_active=True).first()
            if adm_obj.is_actively_occupied and new_bed and not new_bed.is_occupied:
                old_label = adm_obj.assigned_bed_number
                adm_obj.bed_unit = new_bed
                adm_obj.daily_rate_snapshot = new_bed.daily_rate
                adm_obj.assigned_bed_number = f"{new_bed.ward_name} • Room {new_bed.room_number} • {new_bed.bed_code}"
                adm_obj.clinical_admission_reason = (adm_obj.clinical_admission_reason or '') + f"\n[Bed Transfer]: Moved from {old_label} to {adm_obj.assigned_bed_number}"
                adm_obj.save()
            return redirect('inpatient_treatment_detail_view', slug=slug, admission_id=adm_obj.id)

        # 4. DISCHARGE PATIENT & DISPATCH BILL TO RECEPTION BILLING DESK
        elif action_type == 'discharge_inpatient':
            discharge_note = (request.POST.get('discharge_summary_note') or '').strip()
            if adm_obj.is_actively_occupied:
                adm_obj.is_actively_occupied = False
                adm_obj.discharged_at = now_dt
                if discharge_note:
                    adm_obj.clinical_admission_reason = (adm_obj.clinical_admission_reason or '') + f"\n[Discharge Note]: {discharge_note}"
                adm_obj.save()

                delta = now_dt - adm_obj.admitted_at
                days_stayed = max(1, delta.days + (1 if delta.seconds > 3600 else 0))
                daily_rate = resolve_admission_rate(adm_obj)
                total_stay_bill = days_stayed * daily_rate
                ward_title = adm_obj.bed_unit.ward_name if adm_obj.bed_unit else (
                    adm_obj.ward_catalog.ward_name if adm_obj.ward_catalog else adm_obj.get_ward_type_category_display()
                )
                bed_label = adm_obj.bed_unit.bed_code if adm_obj.bed_unit else adm_obj.assigned_bed_number

                if adm_obj.patient:
                    _create_smart_patient_invoice(
                        hospital_config,
                        adm_obj.patient,
                        f"Ward & Emergency: {ward_title} ({bed_label}) • {days_stayed} Day(s) @ ₦{daily_rate:,.0f}/day - ₦{total_stay_bill:,.0f}",
                        total_stay_bill,
                        service_lookup_names=[ward_title]
                    )

            return redirect('doctor_inpatients_view', slug=slug)

    # Compile Stay & Telemetry Series
    end_dt = adm_obj.discharged_at if (not adm_obj.is_actively_occupied and adm_obj.discharged_at) else now_dt
    delta = end_dt - adm_obj.admitted_at
    days_stayed = max(1, delta.days + (1 if delta.seconds > 3600 else 0))
    daily_rate = resolve_admission_rate(adm_obj)
    accrued_bill = days_stayed * daily_rate

    logs_desc = list(InpatientVitalRoundLog.objects.filter(admission=adm_obj).order_by('-recorded_at'))
    logs_asc = list(reversed(logs_desc))

    latest_temp = next((x.temperature_c for x in logs_desc if x.temperature_c is not None), None)
    latest_bp_row = next((x for x in logs_desc if x.systolic_bp is not None and x.diastolic_bp is not None), None)
    latest_pulse = next((x.pulse_bpm for x in logs_desc if x.pulse_bpm is not None), None)
    latest_spo2 = next((x.spo2_pct for x in logs_desc if x.spo2_pct is not None), None)
    latest_sugar = next((x.blood_sugar_mgdl for x in logs_desc if x.blood_sugar_mgdl is not None), None)
    latest_resp = next((x.respiratory_rate for x in logs_desc if x.respiratory_rate is not None), None)
    latest_pain = next((x.pain_level for x in logs_desc if x.pain_level is not None), None)
    latest_weight = next((x.weight_kg for x in logs_desc if x.weight_kg is not None), None)

    import json
    telemetry_payload = {
        'labels': [timezone.localtime(x.recorded_at).strftime('%d %b %H:%M') for x in logs_asc],
        'temp': [x.temperature_c for x in logs_asc],
        'sys': [x.systolic_bp for x in logs_asc],
        'dia': [x.diastolic_bp for x in logs_asc],
        'pulse': [x.pulse_bpm for x in logs_asc],
        'spo2': [x.spo2_pct for x in logs_asc],
        'sugar': [x.blood_sugar_mgdl for x in logs_asc],
        'resp': [x.respiratory_rate for x in logs_asc],
        'pain': [x.pain_level for x in logs_asc],
        'weight': [x.weight_kg for x in logs_asc],
    }

    available_beds = [
        b for b in HospitalBedUnit.objects.filter(profile=hospital_config, is_active=True).order_by('ward_name', 'room_number', 'bed_code')
        if not b.is_occupied
    ]

    context.update({
        'adm': adm_obj,
        'days_stayed': days_stayed,
        'daily_rate': daily_rate,
        'accrued_bill': accrued_bill,
        'vital_logs': logs_desc,
        'latest_temp': latest_temp,
        'latest_bp': f"{latest_bp_row.systolic_bp}/{latest_bp_row.diastolic_bp}" if latest_bp_row else None,
        'latest_pulse': latest_pulse,
        'latest_spo2': latest_spo2,
        'latest_sugar': latest_sugar,
        'latest_resp': latest_resp,
        'latest_pain': latest_pain,
        'latest_weight': latest_weight,
        'telemetry_json': json.dumps(telemetry_payload),
        'available_beds_list': available_beds,
    })
    return render(request, 'belmedicare/inpatient_detail.html', context)




# =========================================================================
# 🔒 CENTRAL PORTAL SECURITY GATEWAY (ISOLATED ROLE ROUTING CONTROLLER)
# =========================================================================
def belmedicare_login_portal_view(request, slug=None):
    """🔒 CENTRAL ENTRY GATEWAY: Authenticates Staff credentials & Patient Home-Monitoring Portal logins"""
    if not slug:
        slug = 'belmedicare'

    active_tenant = get_object_or_404(BelmedicareHospitalTenant, slug_name=slug)
    hospital_config = BelmedicareHospitalProfile.objects.filter(
        tenant_identity=active_tenant
    ).exclude(hero_title="").first() or get_object_or_404(BelmedicareHospitalProfile, tenant_identity=active_tenant)

    error_message = None
    patient_error_message = None

    if request.method == 'POST':
        login_mode = request.POST.get('login_mode', 'staff')

        if login_mode == 'patient_portal':
            patient_id_input = request.POST.get('patient_identifier', '').strip()
            patient_pwd_input = request.POST.get('patient_password', '').strip()

            patient_acct = PatientPortalAccount.objects.filter(
                profile=hospital_config,
                login_identifier__iexact=patient_id_input,
                portal_password=patient_pwd_input,
                is_active=True
            ).select_related('patient').first()

            if patient_acct:
                request.session.pop('portal_auth_user', None)
                request.session.pop('portal_auth_role', None)
                request.session['patient_portal_id'] = patient_acct.id
                request.session['patient_portal_slug'] = slug
                return redirect('patient_portal_dashboard_view', slug=slug)

            else:
                patient_error_message = "Invalid Patient ID / Phone Number or Password. Please check with Reception."
        else:
            username_input = request.POST.get('username', '').strip()
            password_input = request.POST.get('password', '').strip()
            selected_role = request.POST.get('selected_functional_role', 'admin').lower()

            try:
                credential = WebPortalCredential.objects.get(
                    profile=hospital_config,
                    portal_username=username_input,
                    portal_password=password_input,
                    portal_functional_role=selected_role
                )
                request.session.pop('patient_portal_id', None)
                request.session['portal_auth_user'] = credential.portal_username
                request.session['portal_auth_role'] = credential.portal_functional_role

                if hasattr(credential, 'employee_details') and credential.employee_details:
                    staff_card = credential.employee_details
                    staff_card.is_on_duty = True
                    staff_card.save()

                    StaffPortalLoginLog.objects.create(
                        profile=hospital_config,
                        staff=staff_card
                    )

                    now_local = timezone.localtime(timezone.now())
                    today_d = now_local.date()
                    yesterday_d = today_d - timedelta(days=1)
                    active_roster = StaffDutyRoster.objects.filter(
                        profile=hospital_config,
                        staff=staff_card,
                        shift_date=today_d
                    ).exclude(shift_type='off').first()
                    if not active_roster and now_local.hour < 8:
                        active_roster = StaffDutyRoster.objects.filter(
                            profile=hospital_config, staff=staff_card,
                            shift_date=yesterday_d,
                            shift_type__in=('night', 'call24')
                        ).first()

                    if active_roster and not active_roster.clocked_in_at:
                        active_roster.clocked_in_at = timezone.now()
                        active_roster.save(update_fields=['clocked_in_at'])

                return redirect('belmedicare_index_view', slug=slug)


            except WebPortalCredential.DoesNotExist:
                error_message = "Access Denied: Invalid credentials or role selection mismatch for the selected target card layer."

    context = {
        'hospital_config': hospital_config,
        'error_message': error_message,
        'patient_error_message': patient_error_message,
    }
    return render(request, 'belmedicare/login.html', context)

#------ PATIENT DETAILED EHR SHEET PORTAL VIEWER (WITH NURSE PRIVACY MASK) ------#
def patient_detail_view(request, slug=None, patient_id=None):
    """PATIENT DETAILED EHR SHEET PORTAL VIEWER: Compiles full operational histories safely."""
    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    # Fetch targeted patient medical record safely
    patient = get_object_or_404(PatientEMRProfile, id=patient_id, profile=hospital_config)

    # Nurse privacy mask: hide contact & address fields in memory without touching Doctor logic or DB
    if request.session.get('portal_auth_role') == 'nurse':
        patient.patient_phone = None
        patient.patient_email = None
        patient.residential_address = None
        patient.nok_phone = None
        patient.nok_address = None

    # Runtime dynamic calculation to establish precise patient age index
    if patient.date_of_birth:
        patient_age = timezone.now().year - patient.date_of_birth.year
    else:
        patient_age = "--"

    # Fetch latest tracked triage vital metrics directly from your station records
    latest_triage = NursingStationIntake.objects.filter(
        patient=patient,
        profile=hospital_config
    ).order_by('-recorded_at').first()

    # Query running active inpatient bed allocation histories
    active_admission = InpatientWardAdmission.objects.filter(
        patient=patient,
        profile=hospital_config,
        is_actively_occupied=True
    ).order_by('-admitted_at').first()

    # Fetch chronological consultation history
    consultation_history = DoctorConsultationSuite.objects.filter(
        patient=patient,
        profile=hospital_config
    ).order_by('-consulted_at')

    for note in consultation_history:
        if note.ordered_investigations and "Radiography & Imaging" in note.ordered_investigations:
            lab_part, rad_part = note.ordered_investigations.split("Radiography & Imaging", 1)
            note.ordered_investigations = lab_part.strip() or "No diagnostic investigations requested during this session."
            note.systemic_review_notes = "Radiography & Imaging" + rad_part

    # Fetch all completed Laboratory & Radiography results for this patient
    lab_results_history = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        consultation__patient=patient,
        operational_state='completed'
    ).order_by('-logged_at')

    context.update({
        'patient': patient,
        'patient_age': patient_age,
        'latest_triage': latest_triage,
        'active_admission': active_admission,
        'consultation_history': consultation_history,
        'lab_results_history': lab_results_history,
    })

    return render(request, 'belmedicare/patient_detail.html', context)

def patient_directory_view(request, slug=None):
    if not slug: slug = 'belmedicare'
    # 🛑 FIREWALL PASSTHROUGH GATE: Validate custom isolated web sessions
    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') not in ('admin',
                                                                                                    'management',
                                                                                                    'front_desk',
                                                                                                    'doctor'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    # 📥 1. PROCESS INLINE REGISTRATION FORM SUBMISSIONS (POST CHANNELS)
    if request.method == 'POST':
        action_type = request.POST.get('action_type')

        # PATHWAY A: COMPLETE ADMINISTRATIVE DOSSIER REGISTER (ONBOARDING)
        if action_type == 'onboard_patient':
            # --- 👤 IDENTITY & CORE DEMOGRAPHICS (OPTIONAL FALLBACKS) ---
            full_name = request.POST.get('patient_full_name', '').strip()
            gender = request.POST.get('gender') or None
            marital_status = request.POST.get('marital_status') or None
            occupation = request.POST.get('occupation', '').strip() or None
            religion = request.POST.get('religion', '').strip() or None
            account_type = request.POST.get('account_type', 'private')
            hmo_provider_name = request.POST.get('hmo_provider_name', '').strip() or None

            hmo_provider_id = request.POST.get('hmo_provider_id') or None
            hmo_enrollee_id = request.POST.get('hmo_enrollee_id', '').strip() or None
            hmo_plan_id = request.POST.get('hmo_plan_id') or None

            selected_hmo_provider = HMOProvider.objects.filter(
                id=hmo_provider_id,
                profile=hospital_config
            ).first() if hmo_provider_id else None
            selected_hmo_plan = HMOPlan.objects.filter(
                id=hmo_plan_id,
                profile=hospital_config
            ).first() if hmo_plan_id else None

            if selected_hmo_provider:
                hmo_provider_name = selected_hmo_provider.name

            # --- 📅 DOB HANDLING & DYNAMIC AGE STRING FALLBACK ---
            dob_input = request.POST.get('date_of_birth') or None
            if not dob_input:
                age_input = request.POST.get('patient_age', '0')
                try:
                    age_years = int(age_input) if age_input else 0
                except ValueError:
                    age_years = 0
                calculated_birth_year = timezone.now().year - age_years
                computed_dob = f"{calculated_birth_year}-01-01"
            else:
                computed_dob = dob_input

            # --- 📞 LOCATIONALS & CONTACT CHANNELS ---
            phone = request.POST.get('patient_phone', '').strip() or None
            email = request.POST.get('patient_email', '').strip() or None
            address = request.POST.get('residential_address', '').strip() or None
            state_origin = request.POST.get('state_of_origin', '').strip() or None
            lga = request.POST.get('lga', '').strip() or None

            # --- 👪 NEXT OF KIN RELATIONAL MATRIX ---
            nok_name = request.POST.get('nok_name', '').strip() or None
            nok_relationship = request.POST.get('nok_relationship', '').strip() or None
            nok_phone = request.POST.get('nok_phone', '').strip() or None
            nok_address = request.POST.get('nok_address', '').strip() or None

            # --- 🩺 PERMANENT CLINICAL BASES ---
            blood_group = request.POST.get('blood_group') or None
            genotype = request.POST.get('genotype') or None
            known_allergies = request.POST.get('known_allergies', '').strip() or "None Recorded"

            # --- AUTO-GENERATE HIGH-LEVEL PATIENT IDENTIFICATION TOKENS (LAG/2026/001) ---
            current_year = timezone.now().year
            prefix = f"LAG/{current_year}/"
            existing_nums = [
                int(fn.split('/')[-1])
                for fn in PatientEMRProfile.objects.filter(
                    profile=hospital_config,
                    folder_number__startswith=prefix
                ).values_list('folder_number', flat=True)
                if fn.split('/')[-1].isdigit()
            ]
            next_num = (max(existing_nums) + 1) if existing_nums else 1
            folder_number = f"{prefix}{next_num:03d}"

            # --- 💾 EXECUTE MODEL SAVE OPERATION ---
            PatientEMRProfile.objects.create(
                profile=hospital_config,
                folder_number=folder_number,
                patient_full_name=full_name,
                account_type=account_type,
                hmo_provider_name=hmo_provider_name,
                gender=gender,
                date_of_birth=computed_dob,
                marital_status=marital_status,
                occupation=occupation,
                religion=religion,
                patient_phone=phone,
                patient_email=email,
                residential_address=address,
                state_of_origin=state_origin,
                lga=lga,
                nok_name=nok_name,
                nok_relationship=nok_relationship,
                nok_phone=nok_phone,
                nok_address=nok_address,
                blood_group=blood_group,
                genotype=genotype,
                known_allergies=known_allergies,
                hmo_provider = selected_hmo_provider,
                hmo_enrollee_id = hmo_enrollee_id,
                hmo_plan = selected_hmo_plan,

            )
            return redirect('patient_directory_view', slug=slug)
        # PATHWAY B: UPDATE EXISTING PATIENT PROFILES & TRIAGE DATA
        elif action_type == 'update_patient':
            patient_id = request.POST.get('patient_id')
            patient = PatientEMRProfile.objects.filter(id=patient_id, profile=hospital_config).first()

            if patient:
                # Extract input variables
                edit_name = request.POST.get('edit_patient_full_name', '').strip()
                edit_phone = request.POST.get('edit_patient_phone', '').strip()
                edit_gender = request.POST.get('edit_gender')
                edit_blood_group = request.POST.get('edit_blood_group')
                edit_genotype = request.POST.get('edit_genotype')
                edit_marital = request.POST.get('edit_marital_status')
                edit_occupation = request.POST.get('edit_occupation', '').strip() or None
                edit_religion = request.POST.get('edit_religion', '').strip() or None
                edit_address = request.POST.get('edit_residential_address', '').strip() or None
                edit_state = request.POST.get('edit_state_of_origin', '').strip() or None
                edit_lga = request.POST.get('edit_lga', '').strip() or None

                # HMO & Billing Category Updates
                edit_acct_type = request.POST.get('edit_account_type')
                if edit_acct_type in ('private', 'hmo', 'corporate'):
                    patient.account_type = edit_acct_type
                edit_hmo_id = request.POST.get('edit_hmo_provider_id')
                edit_plan_id = request.POST.get('edit_hmo_plan_id')
                edit_enrollee_id = request.POST.get('edit_hmo_enrollee_id', '').strip()
                if edit_acct_type == 'hmo':
                    prov_obj = HMOProvider.objects.filter(id=edit_hmo_id,
                                                          profile=hospital_config).first() if edit_hmo_id else None
                    plan_obj = HMOPlan.objects.filter(id=edit_plan_id,
                                                      profile=hospital_config).first() if edit_plan_id else None
                    patient.hmo_provider = prov_obj
                    patient.hmo_plan = plan_obj
                    patient.hmo_enrollee_id = edit_enrollee_id or None
                    patient.hmo_provider_name = prov_obj.name if prov_obj else (
                                request.POST.get('edit_hmo_provider_name', '').strip() or None)
                elif edit_acct_type == 'corporate':
                    patient.hmo_provider = None
                    patient.hmo_plan = None
                    patient.hmo_enrollee_id = None
                    patient.hmo_provider_name = request.POST.get('edit_hmo_provider_name', '').strip() or None
                elif edit_acct_type == 'private':
                    patient.hmo_provider = None
                    patient.hmo_plan = None
                    patient.hmo_enrollee_id = None
                    patient.hmo_provider_name = None

                # Next of Kin Updates
                patient.nok_name = request.POST.get('edit_nok_name', '').strip() or None
                patient.nok_relationship = request.POST.get('edit_nok_relationship', '').strip() or None
                patient.nok_phone = request.POST.get('edit_nok_phone', '').strip() or None
                patient.nok_address = request.POST.get('edit_nok_address', '').strip() or None

                # Update core patient fields safely
                if edit_name: patient.patient_full_name = edit_name
                if edit_phone: patient.patient_phone = edit_phone
                patient.gender = edit_gender
                patient.blood_group = edit_blood_group if edit_blood_group != 'N/A' else None
                patient.genotype = edit_genotype if edit_genotype != 'N/A' else None
                patient.marital_status = edit_marital
                patient.occupation = edit_occupation
                patient.religion = edit_religion
                patient.residential_address = edit_address
                patient.state_of_origin = edit_state
                patient.lga = edit_lga

                # Extract and patch triage data metrics seamlessly if they are modified
                edit_weight = request.POST.get('edit_weight', '').strip()
                edit_height = request.POST.get('edit_height', '').strip()
                edit_blood_pressure = request.POST.get('edit_blood_pressure', '').strip()

                triage_record = NursingStationIntake.objects.filter(patient=patient, profile=hospital_config).order_by(
                    '-recorded_at').first()
                if triage_record:
                    triage_record.weight = edit_weight if edit_weight else None
                    triage_record.height = edit_height if edit_height else None
                    triage_record.blood_pressure = edit_blood_pressure if edit_blood_pressure else None
                    triage_record.save()
                else:
                    if edit_weight or edit_height or edit_blood_pressure:
                        NursingStationIntake.objects.create(
                            profile=hospital_config,
                            patient=patient,
                            logged_by=context.get('current_staff_card'),
                            weight=edit_weight if edit_weight else None,
                            height=edit_height if edit_height else None,
                            blood_pressure=edit_blood_pressure if edit_blood_pressure else None
                        )

                patient.save()
            return redirect('patient_directory_view', slug=slug)

        # PATHWAY C: DISCHARGE PATIENT FROM BED MATRIX
        elif action_type == 'discharge_patient':
            admission_id = request.POST.get('admission_id')
            if admission_id:
                admission_record = InpatientWardAdmission.objects.filter(id=admission_id,
                                                                         profile=hospital_config).first()
                if admission_record:
                    admission_record.is_actively_occupied = False
                    admission_record.discharged_at = timezone.now()
                    admission_record.save()
            return redirect('patient_directory_view', slug=slug)

    # 🔍 2. SEARCH QUERY FILTERING & LEDGER POPULATION (GET CHANNELS)
    query = request.GET.get('q', '').strip()
    if query:
        base_registry = PatientEMRProfile.objects.filter(
            profile=hospital_config,
            patient_full_name__icontains=query
        ) | PatientEMRProfile.objects.filter(
            profile=hospital_config,
            folder_number__icontains=query
        )
    else:
        base_registry = PatientEMRProfile.objects.filter(profile=hospital_config)

    # ⏳ 3. LIVE STAY DURATION TRACKER ENGINE & AGE RESOLVER
    now = timezone.now()
    for patient in base_registry:
        active_adm = InpatientWardAdmission.objects.filter(
            patient=patient,
            profile=hospital_config,
            is_actively_occupied=True
        ).order_by('-admitted_at').first()

        if active_adm:
            delta = now - active_adm.admitted_at
            active_adm.days_elapsed = max(1, delta.days)
            patient.active_admission = active_adm
            patient.active_admission.ward_name = active_adm.get_ward_type_category_display()
            patient.active_admission.bed_number = active_adm.assigned_bed_number
        else:
            patient.active_admission = None

        # Calculate current age dynamically on the fly based on birth year
        if patient.date_of_birth:
            patient.patient_age = now.year - patient.date_of_birth.year
        else:
            patient.patient_age = "--"

    import json
    hmo_providers_qs = HMOProvider.objects.filter(profile=hospital_config, is_active=True).order_by('name')
    hmo_plans_qs = HMOPlan.objects.filter(profile=hospital_config, is_active=True).select_related('provider').order_by('plan_name')
    context['hmo_providers_list'] = hmo_providers_qs
    context['hmo_plans_json'] = json.dumps([
        {
            'id': pl.id,
            'provider_id': pl.provider_id,
            'plan_name': pl.plan_name,
            'hmo_pct': float(pl.hmo_coverage_pct),
            'patient_pct': float(pl.patient_copay_pct),
        }
        for pl in hmo_plans_qs
    ])

    context['patients_registry'] = base_registry
    return render(request, 'belmedicare/patients.html', context)

def clinical_vitals_view(request, slug=None):
    if not slug: slug = 'belmedicare'
    # 🛑 FIREWALL PASSTHROUGH GATE: Validate custom isolated web sessions
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    # 📥 1. PROCESS INLINE TRIAGE LOG SUBMISSIONS (POST CHANNELS)
    if request.method == 'POST':
        action_type = request.POST.get('action_type')

        if action_type == 'capture_vitals_session':
            patient_id = request.POST.get('patient_id')
            patient = PatientEMRProfile.objects.filter(id=patient_id, profile=hospital_config).first()

            if patient:
                # Extract variables safely from form text inputs
                weight = request.POST.get('weight', '').strip() or None
                height = request.POST.get('height', '').strip() or None
                blood_pressure = request.POST.get('blood_pressure', '').strip() or None
                temp_input = request.POST.get('body_temperature', '').strip() or None
                pulse_input = request.POST.get('pulse_rate', '').strip() or None
                resp_input = request.POST.get('respiratory_rate', '').strip() or None
                spo2_input = request.POST.get('spo2', '').strip() or None

                # Normalize raw text into optional nullable integers
                try: temperature = float(temp_input) if temp_input else None
                except ValueError: temperature = None

                try: pulse_rate = int(pulse_input) if pulse_input else None
                except ValueError: pulse_rate = None

                try: resp_rate = int(resp_input) if resp_input else None
                except ValueError: resp_rate = None

                try: spo2 = int(spo2_input) if spo2_input else None
                except ValueError: spo2 = None

                # 💾 WRITE TO RE-MIGRATED VITALS TABLE
                NursingStationIntake.objects.create(
                    profile=hospital_config,
                    patient=patient,
                    logged_by=context.get('current_staff_card'),
                    weight=weight,
                    height=height,
                    blood_pressure=blood_pressure,
                    body_temperature_celsius=temperature,
                    pulse_rate_bpm=pulse_rate,
                    respiratory_rate_cpm=resp_rate,
                    spo2=spo2  # 🟢 Safely targets the newly created migration column field!
                )
            return redirect('clinical_vitals_view', slug=slug)

    # 🔍 2. PROCESS SEARCH QUERY FILTERS (GET CHANNELS)
    query = request.GET.get('q', '').strip()
    if query:
        base_registry = PatientEMRProfile.objects.filter(
            profile=hospital_config,
            patient_full_name__icontains=query
        ) | PatientEMRProfile.objects.filter(
            profile=hospital_config,
            folder_number__icontains=query
        )
    else:
        base_registry = PatientEMRProfile.objects.filter(profile=hospital_config)

    # ⏳ 3. LIVE TRIAGE HISTORY TELEMETRY MAPPER ENGINE
    now = timezone.now()
    for patient in base_registry:
        latest_log = NursingStationIntake.objects.filter(
            patient=patient,
            profile=hospital_config
        ).order_by('-recorded_at').first()

        if latest_log:
            patient.latest_blood_pressure = latest_log.blood_pressure or "None/None"
            patient.latest_temperature = latest_log.body_temperature_celsius or "None"
            patient.latest_pulse = latest_log.pulse_rate_bpm or "None"
            patient.latest_weight = latest_log.weight or "None"

            # 🟢 EXTRACTING REMAINING CORES FOR POPUP PERSISTENCE:
            patient.latest_height = latest_log.height or "None"
            patient.latest_resp = latest_log.respiratory_rate_cpm or "None"
            patient.latest_spo2 = latest_log.spo2 or "None"

            patient.latest_recorded_date = latest_log.recorded_at
            patient.latest_logged_by = latest_log.logged_by.staff_full_name if latest_log.logged_by else "System"
        else:
            patient.latest_blood_pressure = "None/None"
            patient.latest_temperature = "None"
            patient.latest_pulse = "None"
            patient.latest_weight = "None"

            # 🟢 FALLBACKS FOR EMPTY FOLDERS:
            patient.latest_height = "None"
            patient.latest_resp = "None"
            patient.latest_spo2 = "None"

            patient.latest_recorded_date = None
            patient.latest_logged_by = "--"

        if patient.date_of_birth:
            patient.patient_age = now.year - patient.date_of_birth.year
        else:
            patient.patient_age = "--"

    context['patients_registry'] = base_registry
    return render(request, 'belmedicare/vitals.html', context)

def doctor_consultation_view(request, slug=None):
    if not slug: slug = 'belmedicare'
    # 🛑 FIREWALL PASSTHROUGH GATE: Validate custom isolated web sessions
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    selected_patient = None
    latest_triage = None

    # 🔍 1. PATIENT LOOKUP HUB (GET SEARCH PATHWAY)
    query = request.GET.get('q', '').strip()
    if query:
        # Resolve patient by Folder ID or Name matches within this tenant structure
        selected_patient = PatientEMRProfile.objects.filter(
            profile=hospital_config,
            folder_number__iexact=query
        ).first() or PatientEMRProfile.objects.filter(
            profile=hospital_config,
            patient_full_name__icontains=query
        ).first()

        if selected_patient:
            # Mark latest nurse vitals as opened in DB so red button stays reset across logouts
            NursingStationIntake.objects.filter(
                patient=selected_patient,
                profile=hospital_config,
                doctor_opened_at__isnull=True
            ).update(doctor_opened_at=timezone.now())

            # Dynamically calculate age on the fly
            if selected_patient.date_of_birth:
                selected_patient.patient_age = timezone.now().year - selected_patient.date_of_birth.year
            else:
                selected_patient.patient_age = "--"

            # Pull the single latest triage record logged at the Vitals Station
            latest_triage = NursingStationIntake.objects.filter(
                patient=selected_patient,
                profile=hospital_config
            ).order_by('-recorded_at').first()

    # 📥 PROCESS CLINICAL WORKSPACE MULTI-TAB ENGINE SUBMISSIONS (POST CHANNELS)
    if request.method == 'POST':
        action_type = request.POST.get('action_type')
        patient_id = request.POST.get('patient_id')
        patient_record = PatientEMRProfile.objects.filter(id=patient_id, profile=hospital_config).first()

        # 🟢 PATHWAY A: INDEPENDENT SUB-TAB AJAX DISPATCH (Lab Only / Radiography Only / Pharmacy Only)
        if action_type == 'ajax_dispatch_department' and patient_record:
            dept = request.POST.get('dispatch_department', '').strip()
            current_doctor = context.get('current_staff_card') or ClinicalStaffProfile.objects.filter(
                profile=hospital_config, staff_functional_role='doctor'
            ).first()

            session_key = f"active_consult_id_{patient_record.id}"
            draft_id = request.session.get(session_key)
            consult_obj = DoctorConsultationSuite.objects.filter(
                id=draft_id, profile=hospital_config, patient=patient_record
            ).first() if draft_id else None

            if not consult_obj:
                vitals_to_link = latest_triage
                if latest_triage and DoctorConsultationSuite.objects.filter(vitals_intake=latest_triage).exists():
                    vitals_to_link = None
                consult_obj = DoctorConsultationSuite.objects.create(
                    profile=hospital_config,
                    patient=patient_record,
                    doctor=current_doctor,
                    vitals_intake=vitals_to_link,
                    chief_complaints_text="In-progress clinical consultation",
                    history_of_present_illness="In-progress clinical consultation",
                    past_medical_history="See profile extended history card indices summary",
                    clinical_examination_notes="Consultation in progress...",
                    icd10_diagnosis_heading="In-Progress Clinical Review",
                    diagnostic_management_notes="Awaiting final case note commit.",
                    ordered_investigations="",
                    treatment_plan_summary=f"Authorized by Dr. {current_doctor.staff_full_name if current_doctor else 'Consultant'}",
                    prescription_order_lines=""
                )
                request.session[session_key] = consult_obj.id

            if dept == 'lab':
                checked_test_ids = request.POST.getlist('ordered_investigation_ids')
                urgency_level = request.POST.get('investigation_urgency_status', 'Normal').strip()
                investigation_notes = request.POST.get('investigation_doctor_notes', '').strip()
                matched_tests = DiagnosticTestCatalogMaster.objects.filter(id__in=checked_test_ids)
                for test_item in matched_tests:
                    LaboratoryRadiologyManifest.objects.create(
                        profile=hospital_config,
                        consultation=consult_obj,
                        test_investigation_name=test_item.test_name,
                        priority_tier=urgency_level.lower() if urgency_level else 'normal',
                        operational_state='pending',
                        is_critical_alert=False
                    )
                if matched_tests:
                    summary = f"Urgency Protocol: {urgency_level}\nOrdered Panels:\n" + "\n".join(
                        [f"• {t.test_name} ({t.test_category}) - ₦{t.base_price}" for t in matched_tests]
                    )
                    if investigation_notes:
                        summary += f"\n\n[Clinical Indication Note]: {investigation_notes}"
                    consult_obj.ordered_investigations = summary
                    consult_obj.save(update_fields=['ordered_investigations'])
                return JsonResponse({'status': 'success', 'message': f'{matched_tests.count()} Lab test(s) sent to Laboratory Desk!'})
            elif dept == 'radiography':
                selected_rad_ids = request.POST.getlist('ordered_radiography_ids[]')
                rad_urgency = request.POST.get('radiography_urgency_tier', 'normal')
                rad_clinical_note = request.POST.get('radiography_clinical_indication', '').strip()
                sent_count = 0
                for r_id in selected_rad_ids:
                    rad_obj = RadiographyCatalogMaster.objects.filter(id=r_id, profile=hospital_config).first()
                    if rad_obj:
                        LaboratoryRadiologyManifest.objects.create(
                            profile=hospital_config,
                            consultation=consult_obj,
                            test_investigation_name=f"[RAD] {rad_obj.scan_name}",
                            priority_tier=rad_urgency.lower() if rad_urgency else 'normal',
                            operational_state='pending',
                            laboratory_findings_copy=rad_clinical_note,
                            is_critical_alert=False
                        )
                        sent_count += 1
                return JsonResponse({'status': 'success', 'message': f'{sent_count} scan(s) sent to Radiography Desk!'})


            elif dept == 'pharmacy':

                raw_rx_lines = request.POST.get('prescription_lines', '').strip()

                prescription_doctor_notes = request.POST.get('prescription_doctor_instructions', '').strip()

                sent_count = 0

                for line in raw_rx_lines.splitlines():

                    clean_line = line.strip().lstrip('•-* ').strip()

                    if not clean_line or clean_line.startswith('['):
                        continue

                    drug_title = clean_line.split(' - ')[0].split('(')[0].strip()

                    if drug_title:
                        PharmacyDispensaryInventory.objects.create(

                            profile=hospital_config,

                            consultation=consult_obj,

                            medication_brand_name=drug_title,

                            dosage_frequency_copy=clean_line,

                            quantity_to_dispense=1,

                            is_dispensed_cleared=False

                        )

                        sent_count += 1

                full_rx = raw_rx_lines

                if prescription_doctor_notes:
                    full_rx += f"\n[Administration Notes]:\n{prescription_doctor_notes}"

                if full_rx:
                    consult_obj.prescription_order_lines = full_rx

                    consult_obj.save(update_fields=['prescription_order_lines'])

                return JsonResponse(
                    {'status': 'success', 'message': f'{sent_count} prescription(s) sent to Pharmacy Desk!'})

            elif dept == 'admission':
                ward_id = request.POST.get('ward_catalog_id')
                bed_num = request.POST.get('assigned_bed_number', '').strip() or "Bed 01"
                adm_reason = request.POST.get('admission_clinical_reason', '').strip() or "Inpatient clinical observation & care"
                ward_obj = WardBedCatalogMaster.objects.filter(id=ward_id, profile=hospital_config).first()

                if ward_obj:
                    InpatientWardAdmission.objects.create(
                        profile=hospital_config,
                        patient=patient_record,
                        admitting_clinician=current_doctor,
                        ward_type_category=ward_obj.ward_category,
                        ward_catalog=ward_obj,
                        assigned_bed_number=bed_num,
                        daily_rate_snapshot=ward_obj.daily_bed_rate,
                        clinical_admission_reason=adm_reason,
                        is_actively_occupied=True
                    )

                    adm_line = f"\n[Inpatient Admission]: {ward_obj.ward_name} ({ward_obj.get_ward_category_display()}) • Bed: {bed_num} • Rate: ₦{ward_obj.daily_bed_rate:,.0f}/day\nReason: {adm_reason}"
                    consult_obj.diagnostic_management_notes = (consult_obj.diagnostic_management_notes or "") + adm_line
                    consult_obj.save(update_fields=['diagnostic_management_notes'])

                    return JsonResponse({
                        'status': 'success',
                        'message': f'Patient admitted to {ward_obj.ward_name} ({bed_num})!'
                    })

                return JsonResponse({'status': 'error', 'message': 'Please select a valid Ward or ICU unit.'}, status=400)

            return JsonResponse({'status': 'error', 'message': 'Invalid department dispatch.'}, status=400)

        # 🟢 PATHWAY B: FINAL SAVE CASE NOTE (Commits Full Clinical Notes & Clears Workspace)
        if action_type == 'commit_consultation_sheet' or 'save_draft' in request.POST:
            if patient_record:
                # 1. Extract Clinical History
                hist_pc = request.POST.get('history_presenting_complaint_chief', '').strip()
                hist_hpc = request.POST.get('history_of_presenting_complaint', '').strip()
                hist_pmh = request.POST.get('history_past_medical', '').strip()
                hist_psh = request.POST.get('history_past_surgical', '').strip()
                hist_drug = request.POST.get('history_drug_allergies', '').strip()
                hist_social = request.POST.get('history_family_social', '').strip()

                history_blocks = []
                if hist_pc:
                    history_blocks.append(f"Presenting Complaint: {hist_pc}")
                if hist_hpc:
                    history_blocks.append(f"History of Presenting Complaint: {hist_hpc}")
                if hist_pmh:
                    history_blocks.append(f"Past Medical History: {hist_pmh}")
                if hist_psh:
                    history_blocks.append(f"Past Surgical History: {hist_psh}")
                if hist_drug:
                    history_blocks.append(f"Drug History / Allergies: {hist_drug}")
                if hist_social:
                    history_blocks.append(f"Family / Social History: {hist_social}")
                for key, value in request.POST.items():
                    if key.startswith('custom_hist_') and value.strip():
                        field_label = key.replace('custom_hist_custom_field_', '').replace('_', ' ').title()
                        history_blocks.append(f"{field_label}: {value.strip()}")
                compiled_clinical_history = "\n".join(history_blocks) if history_blocks else "No additional presenting history recorded."

                # 2. Extract Systemic Examination
                exam_findings_list = []
                for field_key, label in [
                    ('exam_general', 'General'), ('exam_heent', 'HEENT'), ('exam_chest', 'Chest / Respiratory'),
                    ('exam_cvs', 'CVS / Cardiovascular'), ('exam_abdomen', 'Abdomen'),
                    ('exam_neuro', 'Neurological'), ('exam_skin', 'Skin / Dermatological'),
                    ('exam_musculoskeletal', 'Musculoskeletal')
                ]:
                    val = request.POST.get(field_key, '').strip()
                    if val:
                        exam_findings_list.append(f"{label}: {val}")
                for key, value in request.POST.items():
                    if key.startswith('custom_exam_') and value.strip():
                        field_label = key.replace('custom_exam_custom_field_', '').replace('_', ' ').title()
                        exam_findings_list.append(f"{field_label}: {value.strip()}")
                compiled_examination_notes = "\n".join(exam_findings_list) if exam_findings_list else "General Examination unremarkable."

                # 3. Extract Diagnosis
                diag_title = request.POST.get('primary_diagnosis_title', '').strip()
                diag_type = request.POST.get('diagnosis_type_status', 'confirmed').strip()
                diag_severity = request.POST.get('diagnosis_severity_level', 'Moderate').strip()
                diag_differentials = request.POST.get('differential_diagnoses_list', '').strip()
                diag_reasoning = request.POST.get('diagnostic_clinical_reasoning_notes', '').strip()
                diag_plan = request.POST.get('diagnostic_assessment_plan_summary', '').strip()
                comorbidities_list = [v.strip() for k, v in request.POST.items() if k.startswith('secondary_diagnosis_') and v.strip()]

                compiled_diagnosis_title = f"{diag_title or 'Routine Review'} ({diag_type.upper()} - {diag_severity})"
                diag_components = []
                if diag_reasoning:
                    diag_components.append(f"[Reasoning]: {diag_reasoning}")
                if diag_differentials:
                    diag_components.append(f"[Differentials]:\n{diag_differentials}")
                if diag_plan:
                    diag_components.append(f"[Plan]:\n{diag_plan}")
                if comorbidities_list:
                    diag_components.append("[Co-existing Comorbidities]:\n• " + "\n• ".join(comorbidities_list))
                compiled_management_directives = "\n\n".join(diag_components) if diag_components else "Routine outpatient clinical care protocols instituted."

                # 4. Extract Lab Tests & Radiography Scans Separately
                checked_test_ids = request.POST.getlist('ordered_investigation_ids')
                urgency_level = request.POST.get('investigation_urgency_status', 'Normal').strip()
                investigation_notes = request.POST.get('investigation_doctor_notes', '').strip()
                matched_tests = DiagnosticTestCatalogMaster.objects.filter(
                    id__in=checked_test_ids) if checked_test_ids else []

                selected_rad_ids = request.POST.getlist('ordered_radiography_ids[]')
                rad_urgency = request.POST.get('radiography_urgency_tier', 'normal')
                rad_clinical_note = request.POST.get('radiography_clinical_indication', '').strip()
                matched_rads = RadiographyCatalogMaster.objects.filter(id__in=selected_rad_ids,
                                                                       profile=hospital_config) if selected_rad_ids else []

                compiled_investigations_text = ""
                if matched_tests:
                    compiled_investigations_text = f"Laboratory Panels ({urgency_level}):\n" + "\n".join(
                        [f"• {t.test_name} ({t.test_category}) - ₦{t.base_price}" for t in matched_tests]
                    )
                    if investigation_notes:
                        compiled_investigations_text += f"\n[Lab Clinical Note]: {investigation_notes}"

                compiled_radiography_text = ""
                if matched_rads:
                    compiled_radiography_text = f"Radiography & Imaging ({rad_urgency.upper()}):\n" + "\n".join(
                        [f"• {r.scan_name} - ₦{r.scan_price}" for r in matched_rads]
                    )
                    if rad_clinical_note:
                        compiled_radiography_text += f"\n[Clinical Indication]: {rad_clinical_note}"

                # 5. Extract Prescriptions
                checked_drug_ids = request.POST.getlist('ordered_prescription_drug_ids')
                matched_drugs = DrugStockCatalogMaster.objects.filter(id__in=checked_drug_ids,
                                                                      profile=hospital_config) if checked_drug_ids else []
                rx_lines_list = []
                for d in matched_drugs:
                    rx_lines_list.append(
                        f"• {d.drug_name} {d.strength or ''} ({d.dosage_form or 'Tablet'}) - ₦{d.price}".replace("  ",
                                                                                                                 " "))
                raw_rx_hidden = request.POST.get('prescription_lines', '').strip()
                if not rx_lines_list and raw_rx_hidden:
                    rx_lines_list = [ln.strip() for ln in raw_rx_hidden.splitlines() if ln.strip()]
                rx_notes = request.POST.get('prescription_doctor_instructions', '').strip()
                compiled_rx_text = "\n".join(rx_lines_list)
                if compiled_rx_text and rx_notes:
                    compiled_rx_text += f"\n[Administration Notes]: {rx_notes}"

                current_doctor = context.get('current_staff_card') or ClinicalStaffProfile.objects.filter(
                    profile=hospital_config, staff_functional_role='doctor'
                ).first()

                session_key = f"active_consult_id_{patient_record.id}"
                draft_id = request.session.pop(session_key, None)
                consult_obj = DoctorConsultationSuite.objects.filter(
                    id=draft_id, profile=hospital_config, patient=patient_record
                ).first() if draft_id else None

                if consult_obj:
                    consult_obj.doctor = current_doctor
                    consult_obj.chief_complaints_text = hist_pc or "Outpatient clinical review"
                    consult_obj.history_of_present_illness = compiled_clinical_history
                    consult_obj.clinical_examination_notes = compiled_examination_notes
                    consult_obj.icd10_diagnosis_heading = compiled_diagnosis_title
                    consult_obj.diagnostic_management_notes = compiled_management_directives
                    if compiled_investigations_text:
                        consult_obj.ordered_investigations = compiled_investigations_text
                    if compiled_radiography_text:
                        consult_obj.systemic_review_notes = compiled_radiography_text
                    if compiled_rx_text:
                        consult_obj.prescription_order_lines = compiled_rx_text
                    consult_obj.treatment_plan_summary = f"Medication regimen authorized by Dr. {current_doctor.staff_full_name if current_doctor else 'Consultant'}"
                    consult_obj.save()
                else:
                    vitals_to_link = latest_triage
                    if latest_triage and DoctorConsultationSuite.objects.filter(vitals_intake=latest_triage).exists():
                        vitals_to_link = None
                    consult_obj = DoctorConsultationSuite.objects.create(
                        profile=hospital_config,
                        patient=patient_record,
                        doctor=current_doctor,
                        vitals_intake=vitals_to_link,
                        chief_complaints_text=hist_pc or "Outpatient clinical review",
                        history_of_present_illness=compiled_clinical_history,
                        past_medical_history=hist_pmh or "See clinical history notes",
                        clinical_examination_notes=compiled_examination_notes,
                        systemic_review_notes=compiled_radiography_text or "No radiography or imaging scans requested during this session.",
                        icd10_diagnosis_heading=compiled_diagnosis_title,
                        diagnostic_management_notes=compiled_management_directives,
                        ordered_investigations=compiled_investigations_text or "No diagnostic investigations requested during this session.",
                        treatment_plan_summary=f"Medication regimen authorized by Dr. {current_doctor.staff_full_name if current_doctor else 'Consultant'}",
                        prescription_order_lines=compiled_rx_text or "No medications prescribed during this session."
                    )

                for test_item in matched_tests:
                    if not LaboratoryRadiologyManifest.objects.filter(consultation=consult_obj,
                                                                      test_investigation_name=test_item.test_name).exists():
                        LaboratoryRadiologyManifest.objects.create(
                            profile=hospital_config,
                            consultation=consult_obj,
                            test_investigation_name=test_item.test_name,
                            priority_tier=urgency_level.lower() if urgency_level else 'normal',
                            operational_state='pending',
                            is_critical_alert=False
                        )

                for rad_obj in matched_rads:
                    rad_tag = f"[RAD] {rad_obj.scan_name}"
                    if not LaboratoryRadiologyManifest.objects.filter(consultation=consult_obj,
                                                                      test_investigation_name=rad_tag).exists():
                        LaboratoryRadiologyManifest.objects.create(
                            profile=hospital_config,
                            consultation=consult_obj,
                            test_investigation_name=rad_tag,
                            priority_tier=rad_urgency.lower() if rad_urgency else 'normal',
                            operational_state='pending',
                            laboratory_findings_copy=rad_clinical_note,
                            is_critical_alert=False
                        )

                for d in matched_drugs:
                    d_title = f"{d.drug_name} {d.strength or ''}".strip()
                    if not PharmacyDispensaryInventory.objects.filter(consultation=consult_obj,
                                                                      medication_brand_name=d_title).exists():
                        PharmacyDispensaryInventory.objects.create(
                            profile=hospital_config,
                            consultation=consult_obj,
                            medication_brand_name=d_title,
                            dosage_frequency_copy=f"{d_title} ({d.dosage_form or 'Tablet'})",
                            quantity_to_dispense=1,
                            is_dispensed_cleared=False
                        )

            return redirect('doctor_consultation_view', slug=slug)

    # ⏳ 3. LIVE CASE HISTORY LEDGER POPULATION
    context['consultation_sheets'] = DoctorConsultationSuite.objects.filter(
        profile=hospital_config
    ).order_by('-consulted_at')

    # Fetches active drug formulations for the Prescription dropdown selector
    context['inventory_items_list'] = DrugStockCatalogMaster.objects.filter(profile=hospital_config)

    # 🟢 CRITICAL SELECTION HOOK: Fetch and pass live laboratory test list catalog
    context['available_lab_tests'] = DiagnosticTestCatalogMaster.objects.filter(profile=hospital_config)

    context['radiography_catalog_list'] = RadiographyCatalogMaster.objects.filter(profile=hospital_config).order_by(
        'scan_name')

    context['ward_catalog_list'] = WardBedCatalogMaster.objects.filter(
        profile=hospital_config, is_active=True
    ).order_by('ward_category', 'ward_name')

    # Map real-time telemetry variables to the template rendering context
    context['selected_patient'] = selected_patient
    context['latest_triage'] = latest_triage

    return render(request, 'belmedicare/consultations.html', context)

def laboratory_radiology_view(request, slug=None):
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    if request.method == 'POST':
        action_type = request.POST.get('action_type')

        # 1. Dismiss / Remove Grouped Pending Lab Order Card via [×] Button
        if action_type == 'dismiss_lab_order':
            raw_ids = request.POST.get('dismiss_order_ids') or request.POST.get('dismiss_order_id', '')
            id_list = [int(x) for x in raw_ids.split(',') if x.strip().isdigit()]
            if id_list:
                LaboratoryRadiologyManifest.objects.filter(
                    id__in=id_list,
                    profile=hospital_config,
                    operational_state='pending'
                ).delete()
            return redirect('laboratory_radiology_view', slug=slug)

        # 2. Save Captured Results as a Completed Record & Send Itemized Bill to Reception
        elif action_type == 'save_laboratory_records':
            raw_selected_ids = request.POST.get('selected_order_ids') or request.POST.get('selected_order_id', '')
            id_list = [int(x) for x in raw_selected_ids.split(',') if x.strip().isdigit()]
            selected_patient_id = request.POST.get('selected_patient_id')
            test_ids = request.POST.getlist('captured_test_catalog_ids[]')
            result_metrics = request.POST.getlist('captured_test_result_metrics[]')
            result_units = request.POST.getlist('captured_test_units[]')
            result_ranges = request.POST.getlist('captured_test_ranges[]')
            result_statuses = request.POST.getlist('captured_test_statuses[]')
            scientist_note = request.POST.get('scientist_clinical_narrative_notes', '').strip()
            sample_collected = request.POST.get('sample_collected_flag') == 'on'

            while len(result_units) < len(test_ids):
                result_units.append('')
            while len(result_ranges) < len(test_ids):
                result_ranges.append('')
            while len(result_statuses) < len(test_ids):
                result_statuses.append('Normal')

            compiled_lines = []
            billed_test_items = []
            total_lab_bill = 0.00
            primary_test_name = "Laboratory Panel"

            for idx, (t_id, res_val, unit_val, range_val, status_val) in enumerate(
                    zip(test_ids, result_metrics, result_units, result_ranges, result_statuses)
            ):
                if t_id and res_val.strip():
                    catalog_obj = DiagnosticTestCatalogMaster.objects.filter(id=t_id).first()
                    t_name = catalog_obj.test_name if catalog_obj else "Diagnostic Test"
                    t_cat = catalog_obj.get_test_category_display() if catalog_obj else "Pathology"
                    t_price = float(catalog_obj.base_price) if (
                            catalog_obj and getattr(catalog_obj, 'base_price', None)
                    ) else 0.00

                    if idx == 0:
                        primary_test_name = t_name

                    clean_unit = unit_val.strip() or "—"
                    clean_range = range_val.strip() or (
                        catalog_obj.normal_reference_range if catalog_obj and catalog_obj.normal_reference_range else "—")
                    clean_status = status_val.strip() or "Normal"

                    compiled_lines.append(
                        f"• [{t_cat}] {t_name}: {res_val.strip()} {clean_unit} | Ref: {clean_range} | Status: {clean_status}"
                    )
                    billed_test_items.append(f"{t_name} - ₦{t_price:,.0f}")
                    total_lab_bill += t_price

            if sample_collected:
                compiled_lines.append("• Sample Status: Collected & Verified")
            if scientist_note:
                compiled_lines.append(f"\n[Pathologist / Scientist Remarks]: {scientist_note}")

            final_findings_text = "\n".join(compiled_lines) or "Laboratory test processed."

            source_orders = LaboratoryRadiologyManifest.objects.filter(
                id__in=id_list,
                profile=hospital_config
            ) if id_list else LaboratoryRadiologyManifest.objects.none()
            first_source = source_orders.first()
            target_consultation = first_source.consultation if first_source else None
            priority_val = first_source.priority_tier if first_source else 'normal'

            if not target_consultation and selected_patient_id:
                target_consultation = DoctorConsultationSuite.objects.filter(
                    profile=hospital_config,
                    patient_id=selected_patient_id
                ).order_by('-consulted_at').first()

            if target_consultation and billed_test_items:
                LaboratoryRadiologyManifest.objects.create(
                    profile=hospital_config,
                    consultation=target_consultation,
                    test_investigation_name=primary_test_name,
                    priority_tier=priority_val,
                    operational_state='completed',
                    laboratory_findings_copy=final_findings_text,
                    processed_by=context.get('current_staff_card'),
                    is_critical_alert=False
                )

                if target_consultation.patient:
                    lab_summary_line = "Lab: " + " • ".join(billed_test_items)
                    _create_smart_patient_invoice(
                        hospital_config,
                        target_consultation.patient,
                        lab_summary_line,
                        total_lab_bill,
                        service_lookup_names=[x.split(' - ₦')[0] for x in billed_test_items]
                    )

                source_orders.filter(operational_state='pending').delete()

            return redirect('laboratory_radiology_view', slug=slug)

    # Fetch test inventory and ONLY active pending Lab orders (strictly excluding [RAD] scans)
    pending_lab_qs = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        operational_state='pending'
    ).exclude(
        test_investigation_name__startswith='[RAD]'
    ).select_related('consultation__patient').order_by('-logged_at')

    grouped_map = {}
    for item in pending_lab_qs:
        group_key = item.consultation_id or f"single_{item.id}"
        if group_key not in grouped_map:
            grouped_map[group_key] = {
                'order_ids': [],
                'first_order': item,
                'patient': item.consultation.patient if item.consultation else None,
                'priority_tier': item.priority_tier,
                'logged_at': item.logged_at,
                'test_names': [],
            }
        grouped_map[group_key]['order_ids'].append(str(item.id))
        grouped_map[group_key]['test_names'].append(item.test_investigation_name)

    grouped_lab_orders = []
    for g in grouped_map.values():
        g['order_ids_csv'] = ",".join(g['order_ids'])
        g['test_names_pipe'] = "|".join(g['test_names'])
        g['test_count'] = len(g['test_names'])
        grouped_lab_orders.append(g)

    context['available_lab_tests'] = DiagnosticTestCatalogMaster.objects.filter(profile=hospital_config)
    context['grouped_lab_orders'] = grouped_lab_orders
    context['laboratory_orders_list'] = pending_lab_qs

    return render(request, 'belmedicare/laboratory.html', context)


# =========================================================================
# 🩻 DEDICATED RADIOGRAPHY ACCOUNT HUB & IMAGING WORKBENCH
# =========================================================================
def radiography_dashboard_view(request, slug=None):
    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') != 'radiography':
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    now_local = timezone.localtime(timezone.now())
    today_date = now_local.date()

    rad_all = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        test_investigation_name__startswith='[RAD]'
    )
    daily_rad = rad_all.filter(logged_at__date=today_date)
    monthly_rad = rad_all.filter(logged_at__year=now_local.year, logged_at__month=now_local.month)

    daily_orders_count = daily_rad.count()
    pending_scans = rad_all.filter(operational_state__in=['pending', 'processing']).count()
    results_ready_count = daily_rad.filter(operational_state='completed').count()
    monthly_orders_count = monthly_rad.count()

    # Exact Radiography Billed Revenue from PatientBillingInvoice
    rad_invoices = PatientBillingInvoice.objects.filter(
        profile=hospital_config,
        invoice_description__startswith='Radiography:'
    )
    daily_rad_income = rad_invoices.filter(
        created_date__date=today_date
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    monthly_rad_income = rad_invoices.filter(
        created_date__year=now_local.year,
        created_date__month=now_local.month
    ).aggregate(total=Sum('bill_total_amount'))['total'] or 0.00

    context.update({
        'daily_orders_count': daily_orders_count,
        'pending_scans_count': pending_scans,
        'results_ready_count': results_ready_count,
        'monthly_orders_count': monthly_orders_count,
        'daily_rad_income': f"{daily_rad_income:,.0f}",
        'monthly_rad_income': f"{monthly_rad_income:,.0f}",
    })
    return render(request, 'belmedicare/radiography_dashboard.html', context)

def radiography_workbench_view(request, slug=None):
    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    if request.method == 'POST':
        action_type = request.POST.get('action_type')

        if action_type == 'dismiss_rad_group':
            order_ids_csv = request.POST.get('dismiss_order_ids', '')
            id_list = [int(x) for x in order_ids_csv.split(',') if x.strip().isdigit()]
            if id_list:
                LaboratoryRadiologyManifest.objects.filter(
                    id__in=id_list, profile=hospital_config, operational_state='pending'
                ).delete()
            return redirect('radiography_workbench_view', slug=slug)




        elif action_type == 'save_radiography_records':

            selected_order_ids_csv = request.POST.get('selected_order_ids', '')

            id_list = [int(x) for x in selected_order_ids_csv.split(',') if x.strip().isdigit()]

            scan_ids = request.POST.getlist('captured_scan_catalog_ids[]')

            scan_modalities = request.POST.getlist('captured_scan_modalities[]')

            scan_indications = request.POST.getlist('captured_scan_indications[]')

            scan_techniques = request.POST.getlist('captured_scan_techniques[]')

            scan_findings = request.POST.getlist('captured_scan_findings[]')

            scan_impressions = request.POST.getlist('captured_scan_impressions[]')

            while len(scan_modalities) < len(scan_ids):
                scan_modalities.append('Digital Radiography (DR)')

            while len(scan_indications) < len(scan_ids):
                scan_indications.append('')

            while len(scan_techniques) < len(scan_ids):
                scan_techniques.append('')

            while len(scan_impressions) < len(scan_ids):
                scan_impressions.append('')

            source_orders = LaboratoryRadiologyManifest.objects.filter(

                id__in=id_list, profile=hospital_config

            ) if id_list else LaboratoryRadiologyManifest.objects.none()

            first_source = source_orders.first()

            target_consultation = first_source.consultation if first_source else None

            scan_blocks = []

            exam_titles = []

            billed_scan_items = []

            total_rad_bill = 0.00

            if target_consultation:

                for idx, (s_id, mod_val, ind_val, tech_val, find_val, imp_val) in enumerate(

                        zip(scan_ids, scan_modalities, scan_indications, scan_techniques, scan_findings,
                            scan_impressions)

                ):

                    if not s_id:
                        continue

                    cat_obj = RadiographyCatalogMaster.objects.filter(id=s_id).first()

                    s_name = cat_obj.scan_name if cat_obj else "Imaging Scan"

                    s_price = float(cat_obj.scan_price) if cat_obj else 0.00

                    clean_mod = mod_val.strip() or "Digital Radiography (DR)"

                    clean_ind = ind_val.strip() or "Diagnostic imaging evaluation."

                    clean_tech = tech_val.strip() or "Standard diagnostic imaging acquisition protocol."

                    clean_imp = imp_val.strip() or "No acute abnormality identified."

                    finding_bullets = []

                    for fl in (find_val.strip() or "Normal study.").splitlines():

                        fl_clean = fl.strip().lstrip('•-* ').strip()

                        if fl_clean:
                            finding_bullets.append(f"• {fl_clean}")

                    block_txt = (

                            f"[Modality]: {clean_mod}\n"

                            f"[Examination]: {s_name}\n"

                            f"[Clinical Indication]: {clean_ind}\n"

                            f"[Technique]: {clean_tech}\n"

                            f"[Findings]:\n" + (
                                "\n".join(finding_bullets) if finding_bullets else "• Normal study.") + "\n"

                                                                                                        f"[Impression]: {clean_imp}"

                    )

                    scan_blocks.append(block_txt)

                    exam_titles.append(s_name)

                    billed_scan_items.append(f"{s_name} - ₦{s_price:,.0f}")

                    total_rad_bill += s_price

                if scan_blocks:

                    combined_title = "[RAD] " + ", ".join(exam_titles)

                    LaboratoryRadiologyManifest.objects.create(

                        profile=hospital_config,

                        consultation=target_consultation,

                        test_investigation_name=combined_title,

                        priority_tier=first_source.priority_tier if first_source else 'normal',

                        operational_state='completed',

                        laboratory_findings_copy="\n===SCAN_BREAK===\n".join(scan_blocks),

                        processed_by=context.get('current_staff_card'),

                        is_critical_alert=False

                    )

                    if target_consultation.patient:
                        _create_smart_patient_invoice(
                            hospital_config,
                            target_consultation.patient,
                            "Radiography: " + " • ".join(billed_scan_items),
                            total_rad_bill,
                            service_lookup_names=[x.split(' - ₦')[0] for x in billed_scan_items]
                        )

                    source_orders.filter(operational_state='pending').delete()

            return redirect('radiography_workbench_view', slug=slug)

    pending_rad_qs = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        operational_state='pending',
        test_investigation_name__startswith='[RAD]'
    ).select_related('consultation__patient', 'consultation__doctor').order_by('-logged_at')

    today = timezone.localtime(timezone.now()).date()
    grouped_map = {}
    for item in pending_rad_qs:
        group_key = item.consultation_id or f"single_{item.id}"
        clean_scan = item.test_investigation_name.replace('[RAD]', '').strip()
        if group_key not in grouped_map:
            pat = item.consultation.patient if item.consultation else None
            age_str = "N/A"
            if pat and pat.date_of_birth:
                years = today.year - pat.date_of_birth.year - (
                            (today.month, today.day) < (pat.date_of_birth.month, pat.date_of_birth.day))
                age_str = f"{years} yrs"
            grouped_map[group_key] = {
                'order_ids': [],
                'patient': pat,
                'patient_age': age_str,
                'doctor': item.consultation.doctor if item.consultation else None,
                'priority_tier': item.priority_tier,
                'clinical_note': item.laboratory_findings_copy or '',
                'scan_names': [],
            }

        grouped_map[group_key]['order_ids'].append(str(item.id))
        grouped_map[group_key]['scan_names'].append(clean_scan)
        if not grouped_map[group_key]['clinical_note'] and item.laboratory_findings_copy:
            grouped_map[group_key]['clinical_note'] = item.laboratory_findings_copy

    grouped_rad_orders = []
    for g in grouped_map.values():
        g['order_ids_csv'] = ",".join(g['order_ids'])
        g['scan_names_pipe'] = "|".join(g['scan_names'])
        g['scan_count'] = len(g['scan_names'])
        grouped_rad_orders.append(g)

    context['available_rad_scans'] = RadiographyCatalogMaster.objects.filter(profile=hospital_config).order_by('scan_name')
    context['grouped_rad_orders'] = grouped_rad_orders
    return render(request, 'belmedicare/radiography.html', context)

# =========================================================================
# =========================================================================
# 💊 PHARMACY DISPENSARY & AUTO-BILLING WORKBENCH VIEW (ZERO DUPLICATION)
# =========================================================================
def pharmacy_inventory_view(request, slug=None):
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    if request.method == 'POST':
        action_type = request.POST.get('action_type')

        # 1. Dismiss / Remove ONLY Un-Dispensed Queue Card via [×] Button
        if action_type == 'dismiss_pharmacy_order':
            dismiss_consult_id = request.POST.get('dismiss_consultation_id')
            dismiss_order_id = request.POST.get('dismiss_order_id')
            if dismiss_consult_id:
                PharmacyDispensaryInventory.objects.filter(
                    consultation_id=dismiss_consult_id,
                    profile=hospital_config,
                    is_dispensed_cleared=False
                ).delete()
            elif dismiss_order_id:
                PharmacyDispensaryInventory.objects.filter(
                    id=dismiss_order_id,
                    profile=hospital_config,
                    is_dispensed_cleared=False
                ).delete()
            return redirect('pharmacy_inventory_view', slug=slug)

        # 2. Dispense All Drugs in Card, Deduct Stock & Send Bill Card to Reception
        elif action_type == 'dispense_and_deduct_stock':
            selected_consult_id = request.POST.get('selected_consultation_id')
            selected_patient_id = request.POST.get('selected_patient_id')
            catalog_ids = request.POST.getlist('dispense_drug_catalog_ids[]')
            drug_names = request.POST.getlist('dispense_drug_names[]')
            quantities = request.POST.getlist('dispense_quantities[]')

            pharmacist_staff = context.get('current_staff_card')
            target_consultation = None

            if selected_consult_id:
                target_consultation = DoctorConsultationSuite.objects.filter(
                    id=selected_consult_id,
                    profile=hospital_config
                ).first()

            if not target_consultation and selected_patient_id:
                target_consultation = DoctorConsultationSuite.objects.filter(
                    profile=hospital_config,
                    patient_id=selected_patient_id
                ).order_by('-consulted_at').first()

            # Pad catalog_ids safely if shorter than drug_names
            while len(catalog_ids) < len(drug_names):
                catalog_ids.append('')

            billed_pharmacy_items = []
            total_pharmacy_bill = 0.00

            # Update existing rows in place & deduct stock cleanly without creating duplicates
            for cat_id, d_name, qty_str in zip(catalog_ids, drug_names, quantities):
                clean_name = (d_name or '').replace(' None', '').replace('None', '').strip()

                if not clean_name:
                    continue

                try:
                    qty_num = max(1, int(qty_str))
                except (ValueError, TypeError):
                    qty_num = 1

                base_name = clean_name.split()[0]

                # Check if an un-dispensed row already exists for this drug in this consultation
                existing_rows = PharmacyDispensaryInventory.objects.filter(
                    profile=hospital_config,
                    consultation=target_consultation,
                    medication_brand_name__icontains=base_name,
                    is_dispensed_cleared=False
                ) if target_consultation else PharmacyDispensaryInventory.objects.none()

                if existing_rows.exists():
                    existing_rows.update(
                        quantity_to_dispense=qty_num,
                        is_dispensed_cleared=True,
                        pharmacist_on_duty=pharmacist_staff
                    )
                elif cat_id and target_consultation:
                    # Only create a new row if the pharmacist explicitly added a brand-new Walk-In OTC drug
                    PharmacyDispensaryInventory.objects.create(
                        profile=hospital_config,
                        consultation=target_consultation,
                        medication_brand_name=clean_name,
                        dosage_frequency_copy="Walk-In OTC Dispensed",
                        quantity_to_dispense=qty_num,
                        is_dispensed_cleared=True,
                        pharmacist_on_duty=pharmacist_staff
                    )

                # Deduct dispensed quantity from DrugStockCatalogMaster & calculate real price
                drug_stock_obj = None
                if cat_id:
                    drug_stock_obj = DrugStockCatalogMaster.objects.filter(id=cat_id, profile=hospital_config).first()
                if not drug_stock_obj and base_name:
                    drug_stock_obj = DrugStockCatalogMaster.objects.filter(
                        profile=hospital_config,
                        drug_name__icontains=base_name
                    ).first()

                unit_price = 0.00
                if drug_stock_obj:
                    unit_price = float(drug_stock_obj.price) if getattr(drug_stock_obj, 'price', None) else 0.00
                    drug_stock_obj.stock_quantity = max(0, drug_stock_obj.stock_quantity - qty_num)
                    drug_stock_obj.save()

                line_subtotal = unit_price * qty_num
                total_pharmacy_bill += line_subtotal
                billed_pharmacy_items.append(f"{clean_name} x{qty_num} - ₦{line_subtotal:,.0f}")

            # Ensure all remaining items in this consultation are marked cleared
            if selected_consult_id:
                PharmacyDispensaryInventory.objects.filter(
                    consultation_id=selected_consult_id,
                    profile=hospital_config,
                    is_dispensed_cleared=False
                ).update(is_dispensed_cleared=True, pharmacist_on_duty=pharmacist_staff)

            # Dispatch confirmed Pharmacy Bill Card straight to Reception's Bill Queue
            if target_consultation and target_consultation.patient and billed_pharmacy_items:
                pharm_summary_line = "Pharmacy: " + " • ".join(billed_pharmacy_items)
                _create_smart_patient_invoice(
                    hospital_config,
                    target_consultation.patient,
                    pharm_summary_line,
                    total_pharmacy_bill,
                    service_lookup_names=[x.split(' x')[0] for x in billed_pharmacy_items]
                )

            return redirect('pharmacy_inventory_view', slug=slug)

    # 🟢 GROUP ONLY UN-DISPENSED PRESCRIPTION ITEMS INTO ONE CARD PER CONSULTATION VISIT
    import json
    orders_qs = PharmacyDispensaryInventory.objects.filter(
        profile=hospital_config,
        is_dispensed_cleared=False
    ).order_by('-issued_at')
    grouped_map = {}

    for order in orders_qs:
        group_key = f"consult_{order.consultation_id}" if order.consultation_id else f"single_{order.id}"

        base_drug_title = order.medication_brand_name.split()[0] if order.medication_brand_name else ""
        matched_stock = DrugStockCatalogMaster.objects.filter(
            profile=hospital_config,
            drug_name__icontains=base_drug_title
        ).first() if base_drug_title else None

        unit_price = int(matched_stock.price) if matched_stock else 0
        stock_qty = matched_stock.stock_quantity if matched_stock else 0

        item_payload = {
            'order_id': order.id,
            'drug_name': order.medication_brand_name,
            'unit_price': unit_price,
            'qty': order.quantity_to_dispense,
            'stock': stock_qty,
        }

        if group_key not in grouped_map:
            grouped_map[group_key] = {
                'consultation_id': order.consultation_id or '',
                'first_order_id': order.id,
                'patient': order.consultation.patient if order.consultation else None,
                'doctor': order.consultation.doctor if order.consultation else None,
                'is_dispensed_cleared': order.is_dispensed_cleared,
                'items': [item_payload],
            }
        else:
            grouped_map[group_key]['items'].append(item_payload)

    grouped_cards = []
    for g in grouped_map.values():
        g['items_json'] = json.dumps(g['items'])
        g['drug_count'] = len(g['items'])
        grouped_cards.append(g)

    today_date = timezone.now().date()
    dispensed_today_qs = PharmacyDispensaryInventory.objects.filter(
        profile=hospital_config,
        is_dispensed_cleared=True,
        issued_at__date=today_date
    )
    dispensed_today_orders = len(set(
        (x.consultation_id, (x.medication_brand_name or "").split()[0].lower())
        for x in dispensed_today_qs if x.medication_brand_name
    ))

    context['pharmacy_orders_list'] = grouped_cards
    context['available_drugs_catalog'] = DrugStockCatalogMaster.objects.filter(profile=hospital_config).order_by('drug_name')
    context['pending_queue_count'] = len(grouped_cards)
    context['dispensed_today_count'] = dispensed_today_orders

    return render(request, 'belmedicare/pharmacy.html', context)



# =========================================================================
# 🩻 ADMIN RADIOGRAPHY & IMAGING MENU REGISTRY
# =========================================================================
def radiography_catalog_view(request, slug=None):
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    if request.method == 'POST':
        action_type = request.POST.get('action_type')

        if action_type == 'add_radiography_scan':
            scan_name = request.POST.get('scan_name', '').strip()
            modality_type = request.POST.get('modality_type', 'xray')
            scan_price_raw = request.POST.get('scan_price', '0')
            try:
                scan_price = float(scan_price_raw)
            except ValueError:
                scan_price = 0.00

            if scan_name:
                RadiographyCatalogMaster.objects.create(
                    profile=hospital_config,
                    scan_name=scan_name,
                    modality_type=modality_type,
                    scan_price=scan_price
                )
            return redirect('radiography_catalog_view', slug=slug)

        elif action_type == 'delete_radiography_scan':
            scan_id = request.POST.get('scan_id')
            if scan_id:
                RadiographyCatalogMaster.objects.filter(id=scan_id, profile=hospital_config).delete()
            return redirect('radiography_catalog_view', slug=slug)

    scans_qs = RadiographyCatalogMaster.objects.filter(profile=hospital_config).order_by('scan_name')
    total_scans = scans_qs.count()
    xray_count = scans_qs.filter(modality_type='xray').count()
    ultrasound_count = scans_qs.filter(modality_type='ultrasound').count()
    total_catalog_value = sum(float(s.scan_price) for s in scans_qs)

    context['radiography_scans_list'] = scans_qs
    context['total_scans_count'] = total_scans
    context['xray_scans_count'] = xray_count
    context['ultrasound_scans_count'] = ultrasound_count
    context['total_scans_value'] = total_catalog_value

    return render(request, 'belmedicare/radiography_catalog.html', context)


def ward_inventory_view(request, slug=None):
    """🛏️ ADMIN & MANAGEMENT BED INVENTORY: Create & manage hospital beds, wards, types & daily rates."""
    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') not in ('admin', 'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    bed_msg = None
    bed_err = None

    if request.method == 'POST':
        action_type = (request.POST.get('action_type') or '').strip()

        if action_type == 'add_bed':
            ward_name = (request.POST.get('ward_name') or 'General Ward').strip()
            room_number = (request.POST.get('room_number') or '101').strip()
            bed_type = (request.POST.get('bed_type') or 'Standard').strip()
            daily_rate_raw = (request.POST.get('daily_rate') or '0').strip()
            custom_code = (request.POST.get('bed_code') or '').strip().upper()

            try:
                daily_rate = max(0.0, float(daily_rate_raw))
            except ValueError:
                daily_rate = 0.0

            if not custom_code:
                existing_codes = HospitalBedUnit.objects.filter(profile=hospital_config).values_list('bed_code', flat=True)
                nums = [int(c.split('-')[-1]) for c in existing_codes if '-' in c and c.split('-')[-1].isdigit()]
                next_n = (max(nums) + 1) if nums else (HospitalBedUnit.objects.filter(profile=hospital_config).count() + 1)
                custom_code = f"BD-{next_n:03d}"

            if HospitalBedUnit.objects.filter(profile=hospital_config, bed_code__iexact=custom_code).exists():
                bed_err = f"Bed ID '{custom_code}' already exists. Please use a unique Bed ID."
            else:
                HospitalBedUnit.objects.create(
                    profile=hospital_config,
                    bed_code=custom_code,
                    ward_name=ward_name,
                    room_number=room_number,
                    bed_type=bed_type,
                    daily_rate=daily_rate,
                    is_active=True,
                )
                return redirect('ward_inventory_view', slug=slug)

        elif action_type == 'edit_bed':
            b_id = request.POST.get('bed_id')
            bed_obj = HospitalBedUnit.objects.filter(id=b_id, profile=hospital_config).first()
            if bed_obj:
                bed_obj.ward_name = (request.POST.get('ward_name') or bed_obj.ward_name).strip()
                bed_obj.room_number = (request.POST.get('room_number') or bed_obj.room_number).strip()
                bed_obj.bed_type = (request.POST.get('bed_type') or bed_obj.bed_type).strip()
                try:
                    bed_obj.daily_rate = max(0.0, float(request.POST.get('daily_rate') or bed_obj.daily_rate))
                except ValueError:
                    pass
                bed_obj.save()
            return redirect('ward_inventory_view', slug=slug)

        elif action_type == 'delete_bed':
            b_id = request.POST.get('bed_id')
            bed_obj = HospitalBedUnit.objects.filter(id=b_id, profile=hospital_config).first()
            if bed_obj:
                if bed_obj.is_occupied:
                    bed_err = f"Cannot delete {bed_obj.bed_code} while a patient is currently admitted on it."
                else:
                    bed_obj.delete()
                    return redirect('ward_inventory_view', slug=slug)

    all_beds = list(HospitalBedUnit.objects.filter(profile=hospital_config, is_active=True).order_by('bed_code'))
    available_count = sum(1 for b in all_beds if not b.is_occupied)
    occupied_count = sum(1 for b in all_beds if b.is_occupied)

    existing_codes = [b.bed_code for b in all_beds]
    nums = [int(c.split('-')[-1]) for c in existing_codes if '-' in c and c.split('-')[-1].isdigit()]
    suggested_bed_code = f"BD-{(max(nums) + 1) if nums else (len(all_beds) + 1):03d}"

    context.update({
        'beds_list': all_beds,
        'total_beds_count': len(all_beds),
        'available_beds_count': available_count,
        'occupied_beds_count': occupied_count,
        'suggested_bed_code': suggested_bed_code,
        'ward_name_choices': HospitalBedUnit.WARD_NAME_CHOICES,
        'bed_type_choices': HospitalBedUnit.BED_TYPE_CHOICES,
        'bed_msg': bed_msg,
        'bed_err': bed_err,
    })
    return render(request, 'belmedicare/ward_inventory.html', context)


def hmo_management_view(request, slug=None):
    """🏥 ADMIN & MANAGEMENT HMO MANAGEMENT: Partners, Plans, Enrollees & Claims Overview"""
    if not slug:
        slug = 'belmedicare'
    role = request.session.get('portal_auth_role')
    if 'portal_auth_user' not in request.session or role not in ('admin', 'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    hmo_msg = None
    hmo_err = None

    if request.method == 'POST':
        action_type = (request.POST.get('action_type') or '').strip()

        if action_type == 'add_hmo_and_plan':
            company_name = (request.POST.get('hmo_company_name') or '').strip()
            contact_email = (request.POST.get('contact_email') or '').strip() or None
            contact_phone = (request.POST.get('contact_phone') or '').strip() or None
            plan_name = (request.POST.get('plan_name') or '').strip() or 'Standard Plan'
            cov_raw = (request.POST.get('coverage_pct') or '100').strip()
            limit_raw = (request.POST.get('annual_limit') or '0').strip()

            try:
                cov_pct = min(100.0, max(0.0, float(cov_raw)))
            except ValueError:
                cov_pct = 100.0
            copay_pct = round(100.0 - cov_pct, 2)

            try:
                annual_limit_val = max(0.0, float(limit_raw))
            except ValueError:
                annual_limit_val = 0.0

            if not company_name:
                hmo_err = "Please enter the HMO Company Name."
            else:
                provider_obj, created = HMOProvider.objects.get_or_create(
                    profile=hospital_config,
                    name__iexact=company_name,
                    defaults={
                        'profile': hospital_config,
                        'name': company_name,
                        'contact_email': contact_email,
                        'contact_phone': contact_phone,
                        'is_active': True,
                    }
                )
                if not created:
                    if contact_email:
                        provider_obj.contact_email = contact_email
                    if contact_phone:
                        provider_obj.contact_phone = contact_phone
                    provider_obj.is_active = True
                    provider_obj.save()

                HMOPlan.objects.update_or_create(
                    provider=provider_obj,
                    plan_name__iexact=plan_name,
                    defaults={
                        'profile': hospital_config,
                        'provider': provider_obj,
                        'plan_name': plan_name,
                        'hmo_coverage_pct': cov_pct,
                        'patient_copay_pct': copay_pct,
                        'annual_limit': annual_limit_val,
                        'is_active': True,
                    }
                )
                return redirect('hmo_management_view', slug=slug)

        elif action_type == 'delete_hmo_plan':
            plan_id = request.POST.get('plan_id')
            plan_obj = HMOPlan.objects.filter(id=plan_id, profile=hospital_config).select_related('provider').first()
            if plan_obj:
                prov = plan_obj.provider
                plan_obj.delete()
                if not prov.plans.exists():
                    prov.delete()
            return redirect('hmo_management_view', slug=slug)


    # Compile rows (one row per HMO Plan so each plan has its own Add Tariff button)
    plans_qs = HMOPlan.objects.filter(profile=hospital_config, is_active=True).select_related('provider').order_by('provider__name', 'plan_name')
    hmo_rows = []
    from django.db.models import Q
    for pl in plans_qs:
        enrollee_cnt = PatientEMRProfile.objects.filter(
            profile=hospital_config,
            account_type='hmo'
        ).filter(
            Q(hmo_plan=pl) | Q(hmo_plan__isnull=True, hmo_provider=pl.provider) | Q(hmo_plan__isnull=True,
                                                                                    hmo_provider__isnull=True,
                                                                                    hmo_provider_name__iexact=pl.provider.name)
        ).count()
        initials = "".join(w for w in (pl.provider.name or "HM").split()[:2]).upper()
        hmo_rows.append({
            'plan': pl,
            'provider': pl.provider,
            'initials': initials,
            'enrollee_count': enrollee_cnt,
        })

    total_partners = HMOProvider.objects.filter(profile=hospital_config, is_active=True).count()
    active_enrollees = PatientEMRProfile.objects.filter(profile=hospital_config, account_type='hmo').count()
    hmo_invoices = PatientBillingInvoice.objects.filter(profile=hospital_config, payment_method='hmo')
    pending_claims_count = hmo_invoices.filter(hmo_claim_status__in=('pending', 'submitted')).count()
    approved_claims_count = hmo_invoices.filter(hmo_claim_status='paid').count()

    context.update({
        'hmo_rows': hmo_rows,
        'total_partners': total_partners,
        'active_enrollees': active_enrollees,
        'pending_claims_count': pending_claims_count,
        'approved_claims_count': approved_claims_count,
        'hmo_msg': hmo_msg,
        'hmo_err': hmo_err,
    })
    return render(request, 'belmedicare/hmo_management.html', context)


def hmo_tariff_setup_view(request, slug=None, plan_id=None):
    """📋 FULL TARIFF BREAKDOWN, ADD TARIFF, EXCEL IMPORT & EXPORT (Admin & Management)"""
    if not slug:
        slug = 'belmedicare'
    role = request.session.get('portal_auth_role')
    if 'portal_auth_user' not in request.session or role not in ('admin', 'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    plan_obj = get_object_or_404(
        HMOPlan.objects.select_related('provider'),
        id=plan_id,
        profile=hospital_config
    )

    hmo_pct = float(plan_obj.hmo_coverage_pct or 0)
    pat_pct = float(plan_obj.patient_copay_pct or 0)
    tariff_msg = None
    tariff_err = None

    # 📥 DOWNLOAD / EXPORT TARIFF SHEET (.XLSX)
    if request.GET.get('export') == 'xlsx':
        import io
        import openpyxl
        from django.http import HttpResponse

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "HMO_Tariff"
        ws.append(["Category", "Service Name", "Normal Price", "HMO Tariff", f"HMO ({hmo_pct:.0f}%)",
                   f"Patient ({pat_pct:.0f}%)"])
        for item in HMOTariffItem.objects.filter(plan=plan_obj).order_by('category', 'service_name'):
            ws.append([
                item.category,
                item.service_name,
                float(item.normal_price),
                float(item.hmo_tariff_price),
                float(item.hmo_pays_amount),
                float(item.patient_pays_amount),
            ])

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        safe_name = f"{plan_obj.provider.name}_{plan_obj.plan_name}_Tariff.xlsx".replace(" ", "_")
        resp = HttpResponse(
            buf.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        resp["Content-Disposition"] = f'attachment; filename="{safe_name}"'
        return resp

    if request.method == 'POST':
        action_type = (request.POST.get('action_type') or '').strip()

        # 1. ADD OR UPDATE SINGLE TARIFF ITEM
        if action_type == 'add_tariff_item':
            category = (request.POST.get('category') or 'Consultation & Lab').strip()
            service_name = (request.POST.get('service_name') or '').strip()
            try:
                hmo_tariff = max(0.0, float(request.POST.get('hmo_tariff_price') or 0))
            except ValueError:
                hmo_tariff = 0.0

            normal_raw = (request.POST.get('normal_price') or '').strip()
            try:
                normal_price = max(0.0, float(normal_raw)) if normal_raw != '' else hmo_tariff
            except ValueError:
                normal_price = hmo_tariff

            hmo_pays = round(hmo_tariff * (hmo_pct / 100.0), 2)
            pat_pays = round(hmo_tariff * (pat_pct / 100.0), 2)

            if not service_name:
                tariff_err = "Please enter the Service / Drug / Scan name."
            else:
                HMOTariffItem.objects.update_or_create(
                    plan=plan_obj,
                    category=category,
                    service_name__iexact=service_name,
                    defaults={
                        'profile': hospital_config,
                        'plan': plan_obj,
                        'category': category,
                        'service_name': service_name,
                        'normal_price': normal_price,
                        'hmo_tariff_price': hmo_tariff,
                        'hmo_pays_amount': hmo_pays,
                        'patient_pays_amount': pat_pays,
                    }
                )
                return redirect('hmo_tariff_setup_view', slug=slug, plan_id=plan_obj.id)

        # 2. BULK IMPORT TARIFF SHEET (.XLSX OR .CSV)
        elif action_type == 'import_tariff_file':
            up_file = request.FILES.get('tariff_file')
            if not up_file:
                tariff_err = "Please choose an .xlsx or .csv tariff file to import."
            else:
                valid_cats = {c[0] for c in HMOTariffItem.TARIFF_CATEGORIES}
                imported_cnt = 0
                rows_to_parse = []
                fname = (up_file.name or '').lower()
                try:
                    if fname.endswith('.csv'):
                        import csv, io
                        text = up_file.read().decode('utf-8-sig', errors='ignore')
                        reader = csv.reader(io.StringIO(text))
                        rows_to_parse = list(reader)[1:]
                    else:
                        import openpyxl
                        wb = openpyxl.load_workbook(up_file, data_only=True)
                        ws = wb.active
                        rows_to_parse = list(ws.iter_rows(values_only=True))[1:]

                    for r in rows_to_parse:
                        if not r or len(r) < 3:
                            continue
                        raw_cat = str(r or '').strip()
                        cat_val = raw_cat if raw_cat in valid_cats else 'Consultation & Lab'
                        svc_name = str(r or '').strip()
                        if not svc_name:
                            continue
                        try:
                            norm_p = float(str(r or 0).replace(',', '').replace('₦', '').strip() or 0)
                        except ValueError:
                            norm_p = 0.0
                        try:
                            tar_p = float(
                                str(r if len(r) > 3 and r is not None else norm_p).replace(',', '').replace('₦',
                                                                                                            '').strip() or norm_p)
                        except ValueError:
                            tar_p = norm_p
                        h_pays = round(tar_p * (hmo_pct / 100.0), 2)
                        p_pays = round(tar_p * (pat_pct / 100.0), 2)

                        HMOTariffItem.objects.update_or_create(
                            plan=plan_obj,
                            category=cat_val,
                            service_name__iexact=svc_name,
                            defaults={
                                'profile': hospital_config,
                                'plan': plan_obj,
                                'category': cat_val,
                                'service_name': svc_name,
                                'normal_price': norm_p,
                                'hmo_tariff_price': tar_p,
                                'hmo_pays_amount': h_pays,
                                'patient_pays_amount': p_pays,
                            }
                        )
                        imported_cnt += 1

                    tariff_msg = f"Imported {imported_cnt} tariff item(s) into {plan_obj.provider.name} — {plan_obj.plan_name}."
                except Exception as exc:
                    tariff_err = f"Unable to import file: {exc}"

        # 3. DELETE TARIFF ITEM
        elif action_type == 'delete_tariff_item':
            item_id = request.POST.get('item_id')
            HMOTariffItem.objects.filter(id=item_id, plan=plan_obj).delete()
            return redirect('hmo_tariff_setup_view', slug=slug, plan_id=plan_obj.id)

    items_qs = HMOTariffItem.objects.filter(plan=plan_obj).order_by('category', 'service_name')
    grouped_sections = []
    for cat_key, cat_label in HMOTariffItem.TARIFF_CATEGORIES:
        cat_items = [x for x in items_qs if x.category == cat_key]
        grouped_sections.append({
            'key': cat_key,
            'label': cat_label,
            'items': cat_items,
        })

    from django.db.models import Q
    plan_enrollees_qs = PatientEMRProfile.objects.filter(
        profile=hospital_config,
        account_type='hmo'
    ).filter(
        Q(hmo_plan=plan_obj)
        | Q(hmo_plan__isnull=True, hmo_provider=plan_obj.provider)
        | Q(hmo_plan__isnull=True, hmo_provider__isnull=True, hmo_provider_name__iexact=plan_obj.provider.name)
    ).order_by('patient_full_name')

    context.update({
        'plan': plan_obj,
        'provider': plan_obj.provider,
        'grouped_sections': grouped_sections,
        'total_tariff_items': items_qs.count(),
        'plan_enrollees': plan_enrollees_qs,
        'enrollees_count': plan_enrollees_qs.count(),
        'category_choices': HMOTariffItem.TARIFF_CATEGORIES,
        'tariff_msg': tariff_msg,
        'tariff_err': tariff_err,
    })

    return render(request, 'belmedicare/hmo_tariff_setup.html', context)



def hmo_enrollees_view(request, slug=None):
    """💳 DEDICATED HMO ENROLLEES DIRECTORY (Reception, Admin & Management)"""
    if not slug:
        slug = 'belmedicare'
    role = request.session.get('portal_auth_role')
    if 'portal_auth_user' not in request.session or role not in ('front_desk', 'admin', 'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    enrollees_qs = PatientEMRProfile.objects.filter(
        profile=hospital_config,
        account_type='hmo'
    ).select_related('hmo_provider', 'hmo_plan').order_by('-registered_at')

    providers_qs = HMOProvider.objects.filter(profile=hospital_config, is_active=True).order_by('name')

    context.update({
        'enrollees_list': enrollees_qs,
        'total_enrollees_count': enrollees_qs.count(),
        'hmo_providers_filter': providers_qs,
    })
    return render(request, 'belmedicare/hmo_enrollees.html', context)


def _is_patient_hmo_enrolled(patient_obj):
    if not patient_obj:
        return False
    return bool(
        (patient_obj.account_type or '').lower() == 'hmo'
        or (patient_obj.hmo_enrollee_id or '').strip()
        or patient_obj.hmo_provider_id
        or patient_obj.hmo_plan_id
    )


def _create_smart_patient_invoice(hospital_config, patient_obj, description_text, raw_total_amount, cashier_staff=None, service_lookup_names=None):
    """🌉 SMART BILLING BRIDGE: Automatically routes HMO patients to HMO Billing & applies HMO Plan Tariff + % Split"""
    is_hmo = _is_patient_hmo_enrolled(patient_obj)
    final_total = float(raw_total_amount or 0)
    hmo_share = 0.0
    patient_share = final_total

    if is_hmo:
        plan_obj = patient_obj.hmo_plan
        if not plan_obj and patient_obj.hmo_provider:
            plan_obj = HMOPlan.objects.filter(profile=hospital_config, provider=patient_obj.hmo_provider, is_active=True).first()
        if not plan_obj and patient_obj.hmo_provider_name:
            plan_obj = HMOPlan.objects.filter(profile=hospital_config, provider__name__iexact=patient_obj.hmo_provider_name.strip(), is_active=True).first()

        # Check negotiated HMO Tariff prices if matching service names exist on the patient's plan
        if plan_obj and service_lookup_names:
            tariff_sum = 0.0
            matched_any = False
            for s_name in service_lookup_names:
                clean_s = (s_name or '').strip()
                if not clean_s:
                    continue
                t_item = HMOTariffItem.objects.filter(plan=plan_obj, service_name__iexact=clean_s).first()
                if t_item and float(t_item.hmo_tariff_price or 0) > 0:
                    tariff_sum += float(t_item.hmo_tariff_price)
                    matched_any = True
            if matched_any and tariff_sum > 0:
                final_total = tariff_sum

        hmo_pct = float(plan_obj.hmo_coverage_pct) if plan_obj else 100.0
        pat_pct = float(plan_obj.patient_copay_pct) if plan_obj else max(0.0, 100.0 - hmo_pct)
        hmo_share = round(final_total * (hmo_pct / 100.0), 2)
        patient_share = round(final_total * (pat_pct / 100.0), 2)

    return PatientBillingInvoice.objects.create(
        profile=hospital_config,
        patient=patient_obj,
        invoice_description=description_text,
        bill_total_amount=final_total,
        payment_method='hmo' if is_hmo else 'cash',
        invoice_state='unpaid',
        hmo_portion_amount=hmo_share,
        patient_copay_amount=patient_share,
        split_mode='plan',
        cashier_staff=cashier_staff,
    )

# =========================================================================
# 💳 CENTRAL BILLING DESK & MULTI-CARD RECEIPT MERGE CONTROLLER
# =========================================================================
def billing_ledger_view(request, slug=None):
    """💳 BILLING & CASHIER COCKPIT: Receives confirmed Lab & Pharmacy bills and merges into receipts"""
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    # ⚡ HANDLE POST ACTIONS (Add Consultation/Card Fee, Mark Paid, Mark Unpaid)
    if request.method == 'POST':
        action_type = request.POST.get('action_type')

        # A. Add Hospital Services (Consultation, Card, Ward, Emergency & Custom Services)
        if action_type == 'add_front_desk_fee':
            patient_id = request.POST.get('target_patient_id')
            patient_obj = PatientEMRProfile.objects.filter(id=patient_id, profile=hospital_config).first()

            service_names = request.POST.getlist('hospital_service_names[]')
            service_prices = request.POST.getlist('hospital_service_prices[]')
            service_qtys = request.POST.getlist('hospital_service_qtys[]')

            billed_lines = []
            total_service_bill = 0.00

            for s_name, s_price_raw, s_qty_raw in zip(service_names, service_prices, service_qtys):
                clean_name = (s_name or '').strip()
                if not clean_name:
                    continue
                try:
                    unit_price = float(s_price_raw or 0)
                except ValueError:
                    unit_price = 0.00
                try:
                    qty = max(1, int(s_qty_raw or 1))
                except ValueError:
                    qty = 1

                if unit_price > 0:
                    line_total = unit_price * qty
                    total_service_bill += line_total
                    label_with_qty = f"{clean_name} x{qty}" if qty > 1 else clean_name
                    billed_lines.append(f"{label_with_qty} - ₦{line_total:,.0f}")

            # Backwards-compatible fallback if single fee fields were submitted
            if not billed_lines:
                single_type = request.POST.get('fee_category')
                try:
                    single_amt = float(request.POST.get('fee_amount', '0') or 0)
                except ValueError:
                    single_amt = 0.00
                if single_type and single_amt > 0:
                    billed_lines.append(f"{single_type} - ₦{single_amt:,.0f}")
                    total_service_bill = single_amt

            if patient_obj and billed_lines and total_service_bill > 0:
                PatientBillingInvoice.objects.create(
                    profile=hospital_config,
                    patient=patient_obj,
                    invoice_description="Ward & Emergency: " + " • ".join(billed_lines),
                    bill_total_amount=total_service_bill,
                    invoice_state='unpaid',
                    cashier_staff=context.get('current_staff_card')
                )

            return redirect('billing_ledger_view', slug=slug)

        elif action_type == 'delete_single_billing_invoice':
            del_id = request.POST.get('delete_invoice_id')
            if del_id and del_id.isdigit():
                PatientBillingInvoice.objects.filter(
                    id=int(del_id),
                    profile=hospital_config
                ).delete()
            return redirect('billing_ledger_view', slug=slug)


        # B. Mark Selected Invoice Card(s) as PAID
        elif action_type == 'mark_invoices_paid':
            raw_ids = request.POST.get('selected_invoice_ids', '')
            id_list = [int(x) for x in raw_ids.split(',') if x.strip().isdigit()]
            if id_list:
                PatientBillingInvoice.objects.filter(
                    id__in=id_list,
                    profile=hospital_config
                ).update(
                    invoice_state='paid',
                    cashier_staff=context.get('current_staff_card')
                )
            return redirect('billing_ledger_view', slug=slug)

        # C. Mark Selected Invoice Card(s) as UNPAID
        elif action_type == 'mark_invoices_unpaid':
            raw_ids = request.POST.get('selected_invoice_ids', '')
            id_list = [int(x) for x in raw_ids.split(',') if x.strip().isdigit()]
            if id_list:
                PatientBillingInvoice.objects.filter(
                    id__in=id_list,
                    profile=hospital_config
                ).update(invoice_state='unpaid')
            return redirect('billing_ledger_view', slug=slug)

    # 📦 PREPARE QUEUE CARDS FOR TEMPLATE
    import json
    invoices_qs = PatientBillingInvoice.objects.filter(
        profile=hospital_config
    ).exclude(
        payment_method='hmo'
    ).exclude(
        patient__account_type='hmo'
    ).select_related('patient').order_by('-id')
    bill_cards = []

    for inv in invoices_qs:
        pt = inv.patient
        latest_consult = DoctorConsultationSuite.objects.filter(
            profile=hospital_config,
            patient=pt
        ).select_related('doctor').order_by('-consulted_at').first()

        doctor_name = f"Dr. {latest_consult.doctor.staff_full_name}" if (latest_consult and latest_consult.doctor) else "Duty Physician"
        is_hmo = (pt.account_type or '').lower() == 'hmo'
        hmo_label = f"HMO \u2022 {pt.hmo_provider_name or 'Insured'}" if is_hmo else "Private"

        desc = (inv.invoice_description or "Clinical Service").replace(" None", "")

        category = "front_desk"
        if desc.startswith("Lab:"):
            category = "lab"
        elif desc.startswith("Pharmacy:"):
            category = "pharmacy"
        elif desc.startswith("Radiography:"):
            category = "radiography"

        card_payload = {
            'invoice_id': inv.id,
            'patient_id': pt.id,
            'patient_name': pt.patient_full_name,
            'folder_number': pt.folder_number,
            'age': getattr(pt, 'age', 'N/A'),
            'gender': getattr(pt, 'gender', 'N/A'),
            'visit_date': inv.created_date.strftime("%d %b %Y \u2022 %I:%M %p") if inv.created_date else "Today",
            'is_hmo': is_hmo,
            'hmo_label': hmo_label,
            'hmo_provider': pt.hmo_provider_name or "HMO",
            'doctor_name': doctor_name,
            'service_description': desc,
            'category': category,
            'amount': float(inv.bill_total_amount),
            'invoice_state': inv.invoice_state,
        }
        card_payload['json_data'] = json.dumps(card_payload)
        bill_cards.append(card_payload)

    context['bill_cards_list'] = bill_cards
    return render(request, 'belmedicare/billing.html', context)


def hmo_billing_view(request, slug=None):
    """🏥 DEDICATED HMO BILLING DESK ([All] | [Patient Paid] | [HMO Bill])"""
    if not slug:
        slug = 'belmedicare'
    role = request.session.get('portal_auth_role')
    if 'portal_auth_user' not in request.session or role not in ('admin', 'management', 'front_desk'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    if request.method == 'POST':
        action_type = (request.POST.get('action_type') or '').strip()

        if action_type in ('generate_hmo_bill', 'mark_patient_copay_paid', 'send_to_hmo_claim'):
            raw_ids = request.POST.get('selected_invoice_ids', '')
            id_list = [int(x) for x in raw_ids.split(',') if x.strip().isdigit()]
            split_mode = (request.POST.get('split_mode') or 'plan').strip()
            pa_code = (request.POST.get('hmo_authorization_code') or '').strip() or None

            if id_list:
                selected_qs = PatientBillingInvoice.objects.filter(
                    id__in=id_list,
                    profile=hospital_config
                ).select_related('patient', 'patient__hmo_plan', 'patient__hmo_provider').order_by('-id')

                first_inv = selected_qs.first()
                existing_batch = next((x.hmo_claim_batch_code for x in selected_qs if x.hmo_claim_batch_code), None)
                shared_batch_code = existing_batch or (f"CLM-{first_inv.id:03d}" if first_inv else None)

                for inv in selected_qs:
                    total_amt = float(inv.bill_total_amount or 0)
                    pt = inv.patient
                    plan_obj = pt.hmo_plan
                    if not plan_obj and pt.hmo_provider:
                        plan_obj = HMOPlan.objects.filter(profile=hospital_config, provider=pt.hmo_provider, is_active=True).first()
                    if not plan_obj and pt.hmo_provider_name:
                        plan_obj = HMOPlan.objects.filter(profile=hospital_config, provider__name__iexact=pt.hmo_provider_name.strip(), is_active=True).first()

                    hmo_pct = float(plan_obj.hmo_coverage_pct) if plan_obj else 100.0
                    pat_pct = float(plan_obj.patient_copay_pct) if plan_obj else max(0.0, 100.0 - hmo_pct)

                    if split_mode == 'hmo_all':
                        inv.hmo_portion_amount = total_amt
                        inv.patient_copay_amount = 0.0
                    elif split_mode == 'patient_all':
                        inv.hmo_portion_amount = 0.0
                        inv.patient_copay_amount = total_amt
                    else:
                        inv.hmo_portion_amount = round(total_amt * (hmo_pct / 100.0), 2)
                        inv.patient_copay_amount = round(total_amt * (pat_pct / 100.0), 2)

                    inv.split_mode = split_mode
                    inv.payment_method = 'hmo'
                    if shared_batch_code:
                        inv.hmo_claim_batch_code = shared_batch_code
                    if pa_code:
                        inv.hmo_authorization_code = pa_code

                    if action_type == 'mark_patient_copay_paid':
                        inv.invoice_state = 'paid'
                        inv.cashier_staff = context.get('current_staff_card')
                    elif action_type == 'send_to_hmo_claim':
                        inv.hmo_claim_status = 'submitted'

                    inv.save()

                return redirect('hmo_billing_view', slug=slug)

            elif action_type == 'delete_hmo_invoice':
                del_id = request.POST.get('delete_invoice_id')
                del_ids_raw = request.POST.get('delete_invoice_ids', '')
                if del_id and del_id.isdigit():
                    PatientBillingInvoice.objects.filter(id=int(del_id), profile=hospital_config).delete()
                elif del_ids_raw:
                    id_list = [int(x) for x in del_ids_raw.split(',') if x.strip().isdigit()]
                    if id_list:
                        PatientBillingInvoice.objects.filter(id__in=id_list, profile=hospital_config).delete()
                return redirect('hmo_billing_view', slug=slug)

    from django.db.models import Q
    import json

    hmo_qs = PatientBillingInvoice.objects.filter(
        profile=hospital_config
    ).filter(
        Q(payment_method='hmo') | Q(patient__account_type='hmo')
    ).select_related('patient', 'patient__hmo_provider', 'patient__hmo_plan').order_by('-id')

    all_cards = []
    patient_paid_groups = {}
    hmo_bill_groups = {}
    pending_total_sum = 0.0
    patient_paid_sum = 0.0

    for inv in hmo_qs:
        pt = inv.patient
        plan_obj = pt.hmo_plan
        if not plan_obj and pt.hmo_provider:
            plan_obj = HMOPlan.objects.filter(profile=hospital_config, provider=pt.hmo_provider, is_active=True).first()
        if not plan_obj and pt.hmo_provider_name:
            plan_obj = HMOPlan.objects.filter(profile=hospital_config, provider__name__iexact=pt.hmo_provider_name.strip(), is_active=True).first()

        hmo_name = pt.hmo_provider.name if pt.hmo_provider else (pt.hmo_provider_name or "HMO Scheme")
        plan_name = plan_obj.plan_name if plan_obj else "Standard Plan"
        hmo_pct = float(plan_obj.hmo_coverage_pct) if plan_obj else 100.0
        pat_pct = float(plan_obj.patient_copay_pct) if plan_obj else max(0.0, 100.0 - hmo_pct)

        desc = (inv.invoice_description or "Clinical Service").replace(" None", "")
        tot = float(inv.bill_total_amount or 0)
        hmo_amt = float(inv.hmo_portion_amount or 0)
        pat_amt = float(inv.patient_copay_amount or 0)
        if hmo_amt == 0 and pat_amt == 0 and tot > 0:
            hmo_amt = round(tot * (hmo_pct / 100.0), 2)
            pat_amt = round(tot - hmo_amt, 2)

        visit_str = timezone.localtime(inv.created_date).strftime("%d %b %Y • %I:%M %p") if inv.created_date else "Today"

        if inv.invoice_state != 'paid':
            pending_total_sum += tot
        else:
            patient_paid_sum += pat_amt

        payload = {
            'invoice_id': inv.id,
            'patient_id': pt.id,
            'patient_name': pt.patient_full_name,
            'folder_number': pt.folder_number,
            'hmo_name': hmo_name,
            'hmo_enrollee_id': pt.hmo_enrollee_id or "Not Recorded",
            'plan_name': plan_name,
            'hmo_pct': hmo_pct,
            'pat_pct': pat_pct,
            'pa_code': inv.hmo_authorization_code or "",
            'batch_code': inv.hmo_claim_batch_code or "",
            'claim_status': inv.hmo_claim_status or "pending",
            'visit_date': visit_str,
            'service_description': desc,
            'amount': tot,
            'hmo_amount': hmo_amt,
            'patient_amount': pat_amt,
            'invoice_state': inv.invoice_state,
        }
        payload['json_data'] = json.dumps(payload)
        all_cards.append(payload)

        batch_key = inv.hmo_claim_batch_code or f"INV_{inv.id}"

        # Build dedicated Patient Paid Card (Patient Co-Pay % amount ONLY)
        if inv.invoice_state == 'paid':
            if batch_key not in patient_paid_groups:
                patient_paid_groups[batch_key] = {
                    'batch_code': inv.hmo_claim_batch_code or f"CLM-{inv.id:03d}",
                    'patient_name': pt.patient_full_name,
                    'folder_number': pt.folder_number,
                    'hmo_name': hmo_name,
                    'plan_name': plan_name,
                    'pat_pct': pat_pct,
                    'enrollee_id': pt.hmo_enrollee_id or "Not Recorded",
                    'visit_date': visit_str,
                    'patient_paid_total': 0.0,
                    'services': [],
                }
            patient_paid_groups[batch_key]['patient_paid_total'] += pat_amt
            patient_paid_groups[batch_key]['services'].append(desc)

        # Build dedicated HMO Bill Card (HMO Covered % amount ONLY)
        if inv.hmo_claim_batch_code:
            if batch_key not in hmo_bill_groups:
                hmo_bill_groups[batch_key] = {
                    'batch_code': inv.hmo_claim_batch_code,
                    'patient_id': pt.id,
                    'patient_name': pt.patient_full_name,
                    'folder_number': pt.folder_number,
                    'hmo_name': hmo_name,
                    'plan_name': plan_name,
                    'hmo_pct': hmo_pct,
                    'enrollee_id': pt.hmo_enrollee_id or "Not Recorded",
                    'pa_code': inv.hmo_authorization_code or "",
                    'claim_status': inv.hmo_claim_status or "pending",
                    'visit_date': visit_str,
                    'hmo_bill_total': 0.0,
                    'services': [],
                    'invoice_ids': [],
                    'payloads': [],
                }
            hmo_bill_groups[batch_key]['hmo_bill_total'] += hmo_amt
            hmo_bill_groups[batch_key]['services'].append(desc)
            hmo_bill_groups[batch_key]['invoice_ids'].append(str(inv.id))
            hmo_bill_groups[batch_key]['payloads'].append(payload)

    for grp in hmo_bill_groups.values():
        grp['json_list'] = json.dumps(grp['payloads'])

    context.update({
        'hmo_cards_list': all_cards,
        'patient_paid_cards': list(patient_paid_groups.values()),
        'hmo_bill_cards': list(hmo_bill_groups.values()),
        'unpaid_hmo_total': pending_total_sum,
        'paid_hmo_total': patient_paid_sum,
    })
    return render(request, 'belmedicare/hmo_billing.html', context)

def hmo_claims_view(request, slug=None):
    """📑 HMO CLAIMS RECONCILIATION & BATCH EXPORT DESK (Merged Patient Claims + Excel Export)"""
    if not slug:
        slug = 'belmedicare'
    role = request.session.get('portal_auth_role')
    if 'portal_auth_user' not in request.session or role not in ('admin', 'management', 'front_desk'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    from django.db.models import Q

    base_qs = PatientBillingInvoice.objects.filter(
        profile=hospital_config,
        hmo_claim_batch_code__isnull=False,
        hmo_claim_status__in=('submitted', 'paid', 'rejected')
    ).select_related('patient', 'patient__hmo_provider', 'patient__hmo_plan').order_by('-id')

    def _compute_inv_amounts(inv):
        pt = inv.patient
        plan_obj = pt.hmo_plan
        if not plan_obj and pt.hmo_provider:
            plan_obj = HMOPlan.objects.filter(profile=hospital_config, provider=pt.hmo_provider, is_active=True).first()
        if not plan_obj and pt.hmo_provider_name:
            plan_obj = HMOPlan.objects.filter(profile=hospital_config, provider__name__iexact=pt.hmo_provider_name.strip(), is_active=True).first()
        tot = float(inv.bill_total_amount or 0)
        hmo_pay = float(inv.hmo_portion_amount or 0)
        pat_pay = float(inv.patient_copay_amount or 0)
        if hmo_pay == 0 and pat_pay == 0 and tot > 0:
            cov = float(plan_obj.hmo_coverage_pct) if plan_obj else 100.0
            hmo_pay = round(tot * (cov / 100.0), 2)
            pat_pay = round(tot - hmo_pay, 2)
        return plan_obj, tot, hmo_pay, pat_pay

    # 📥 EXCEL EXPORT (SINGLE MERGED CLAIM OR ALL CLAIMS BATCH)
    if request.GET.get('export') == 'xlsx':
        import io
        import openpyxl
        from django.http import HttpResponse

        raw_ids = (request.GET.get('invoice_ids') or '').strip()
        single_ids = [int(x) for x in raw_ids.split(',') if x.strip().isdigit()]
        export_qs = base_qs.filter(id__in=single_ids) if single_ids else base_qs

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "HMO_Claims"
        ws.append([
            "Claim ID", "Date", "Folder ID", "Patient Name", "HMO Provider",
            "Plan Tier", "Enrollee ID", "PA Code", "Services Rendered",
            "Total Tariff (₦)", "Patient Co-Pay (₦)", "HMO Amount To Pay (₦)", "Claim Status"
        ])
        for inv in export_qs:
            pt = inv.patient
            plan_obj, tot, hmo_pay, pat_pay = _compute_inv_amounts(inv)
            hmo_name = pt.hmo_provider.name if pt.hmo_provider else (pt.hmo_provider_name or "HMO Scheme")
            plan_name = plan_obj.plan_name if plan_obj else "Standard"
            c_code = inv.hmo_claim_batch_code or f"CLM-{inv.id:03d}"
            ws.append([
                c_code,
                timezone.localtime(inv.created_date).strftime("%Y-%m-%d %H:%M") if inv.created_date else "",
                pt.folder_number,
                pt.patient_full_name,
                hmo_name,
                plan_name,
                pt.hmo_enrollee_id or "",
                inv.hmo_authorization_code or "",
                (inv.invoice_description or "").replace(" None", ""),
                tot,
                pat_pay,
                hmo_pay,
                inv.get_hmo_claim_status_display(),
            ])

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        fname = f"{export_qs.first().hmo_claim_batch_code or 'HMO'}_Claim.xlsx" if (single_ids and export_qs.exists()) else "HMO_Claims_Statement.xlsx"
        resp = HttpResponse(
            buf.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        resp["Content-Disposition"] = f'attachment; filename="{fname}"'
        return resp

    # ⚡ HANDLE MERGED CLAIM STATUS UPDATES
    if request.method == 'POST':
        action_type = (request.POST.get('action_type') or '').strip()
        raw_ids = (request.POST.get('invoice_ids') or '').strip()
        id_list = [int(x) for x in raw_ids.split(',') if x.strip().isdigit()]
        if id_list:
            target_qs = base_qs.filter(id__in=id_list)
            if action_type == 'submit_to_hmo':
                target_qs.update(hmo_claim_status='submitted')
            elif action_type == 'mark_claim_paid':
                target_qs.update(
                    hmo_claim_status='paid',
                    invoice_state='paid',
                    cashier_staff=context.get('current_staff_card')
                )
            elif action_type == 'mark_claim_rejected':
                target_qs.update(hmo_claim_status='rejected')
            elif action_type == 'delete_claim_batch':
                target_qs.delete()

        return redirect('hmo_claims_view', slug=slug)

    import json
    from django.utils.timesince import timesince

    now_local = timezone.localtime(timezone.now())
    grouped_map = {}

    for inv in base_qs:
        pt = inv.patient
        plan_obj, tot, hmo_pay, pat_pay = _compute_inv_amounts(inv)
        hmo_name = pt.hmo_provider.name if pt.hmo_provider else (pt.hmo_provider_name or "HMO Scheme")
        plan_name = plan_obj.plan_name if plan_obj else "Standard"
        batch_key = inv.hmo_claim_batch_code if inv.hmo_claim_batch_code else f"SINGLE_{inv.id}"
        claim_code = inv.hmo_claim_batch_code if inv.hmo_claim_batch_code else f"CLM-{inv.id:03d}"
        desc = (inv.invoice_description or "Clinical Service").replace(" None", "")

        if batch_key not in grouped_map:
            grouped_map[batch_key] = {
                'invoice_ids': [],
                'claim_code': claim_code,
                'patient_name': pt.patient_full_name,
                'folder_number': pt.folder_number,
                'hmo_plan_label': f"{hmo_name} - {plan_name}",
                'enrollee_id': pt.hmo_enrollee_id or "Not Recorded",
                'pa_code': inv.hmo_authorization_code or "Not Entered",
                'descriptions': [],
                'total_tariff': 0.0,
                'hmo_to_pay': 0.0,
                'patient_copay': 0.0,
                'status': inv.hmo_claim_status or 'pending',
                'status_label': inv.get_hmo_claim_status_display(),
                'updated_at': inv.hmo_claim_updated_at,
                'created_date': inv.created_date,
            }
        grp = grouped_map[batch_key]
        grp['invoice_ids'].append(str(inv.id))
        grp['descriptions'].append(desc)
        grp['total_tariff'] += tot
        grp['hmo_to_pay'] += hmo_pay
        grp['patient_copay'] += pat_pay
        if grp['pa_code'] == "Not Entered" and inv.hmo_authorization_code:
            grp['pa_code'] = inv.hmo_authorization_code

    claims_list = []
    total_claims_cnt = 0
    this_month_cnt = 0
    pending_cnt = 0
    paid_amount_sum = 0.0
    unpaid_hmo_cnt = 0
    unpaid_hmo_sum = 0.0
    rejected_cnt = 0
    rejected_sum = 0.0

    for grp in grouped_map.values():
        st = grp['status']
        total_claims_cnt += 1
        if grp['created_date'] and grp['created_date'].year == now_local.year and grp['created_date'].month == now_local.month:
            this_month_cnt += 1

        if st == 'pending':
            pending_cnt += 1
            unpaid_hmo_cnt += 1
            unpaid_hmo_sum += grp['hmo_to_pay']
        elif st == 'submitted':
            unpaid_hmo_cnt += 1
            unpaid_hmo_sum += grp['hmo_to_pay']
        elif st == 'paid':
            paid_amount_sum += grp['hmo_to_pay']
        elif st == 'rejected':
            rejected_cnt += 1
            rejected_sum += grp['hmo_to_pay']

        ids_csv = ",".join(grp['invoice_ids'])
        updated_ago = f"{timesince(grp['updated_at'])} ago" if grp['updated_at'] else "Just now"
        payload = {
            'invoice_ids_csv': ids_csv,
            'claim_code': grp['claim_code'],
            'patient_name': grp['patient_name'],
            'folder_number': grp['folder_number'],
            'hmo_plan_label': grp['hmo_plan_label'],
            'enrollee_id': grp['enrollee_id'],
            'pa_code': grp['pa_code'],
            'item_count': len(grp['invoice_ids']),
            'services_summary': " | ".join(grp['descriptions']),
            'total_tariff': grp['total_tariff'],
            'hmo_to_pay': grp['hmo_to_pay'],
            'patient_copay': grp['patient_copay'],
            'status': st,
            'status_label': grp['status_label'],
            'updated_ago': updated_ago,
        }
        payload['json_data'] = json.dumps(payload)
        claims_list.append(payload)

    context.update({
        'claims_list': claims_list,
        'total_claims_cnt': total_claims_cnt,
        'this_month_cnt': this_month_cnt,
        'pending_cnt': pending_cnt,
        'paid_amount_sum': paid_amount_sum,
        'unpaid_hmo_cnt': unpaid_hmo_cnt,
        'unpaid_hmo_sum': unpaid_hmo_sum,
        'rejected_cnt': rejected_cnt,
        'rejected_sum': rejected_sum,
    })
    return render(request, 'belmedicare/hmo_claims.html', context)


# =========================================================================
# 🔒 EXTRA DESK CONTROLLERS FOR THE ADDITIONAL SIDEBAR NAVIGATION VIEWS
# =========================================================================

def doctor_roster_view(request, slug=None):
    if not slug: slug = 'belmedicare'
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    context['doctors_list'] = ClinicalStaffProfile.objects.filter(profile=hospital_config,
                                                                  staff_functional_role='doctor')
    return render(request, 'belmedicare/doctor_roster.html', context)


def all_staff_view(request, slug=None):
    if not slug: slug = 'belmedicare'
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    context['all_staff_list'] = ClinicalStaffProfile.objects.filter(profile=hospital_config)
    return render(request, 'belmedicare/all_staff.html', context)


def appointments_manifest_view(request, slug=None):
    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    if request.method == 'POST':
        action_type = request.POST.get('action_type')

        # 1. Book New Appointment
        if action_type == 'book_appointment':
            patient_id = request.POST.get('patient_id')
            doctor_id = request.POST.get('doctor_id')
            date_str = request.POST.get('appointment_date', '').strip()
            time_str = request.POST.get('time_slot_hour', '').strip()
            reason_str = request.POST.get('visit_purpose_notes', '').strip() or "Routine checkup"

            patient_obj = PatientEMRProfile.objects.filter(id=patient_id, profile=hospital_config).first()
            doctor_obj = ClinicalStaffProfile.objects.filter(
                id=doctor_id, profile=hospital_config, staff_functional_role='doctor'
            ).first()

            if patient_obj and doctor_obj and date_str and time_str:
                from datetime import datetime
                try:
                    parsed_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                except ValueError:
                    parsed_date = timezone.localtime(timezone.now()).date()

                parsed_time = None
                for fmt in ("%I:%M %p", "%H:%M"):
                    try:
                        parsed_time = datetime.strptime(time_str, fmt).time()
                        break
                    except ValueError:
                        continue

                if parsed_time:
                    DoctorAppointmentManifest.objects.create(
                        profile=hospital_config,
                        patient=patient_obj,
                        assigned_clinician=doctor_obj,
                        appointment_date=parsed_date,
                        time_slot_hour=parsed_time,
                        appointment_status='scheduled',
                        visit_purpose_notes=reason_str
                    )
            return redirect(f"{request.path}?date={date_str}" if date_str else 'appointments_manifest_view')

        # 2. Check-In Patient on Arrival
        elif action_type == 'check_in_appointment':
            app_id = request.POST.get('appointment_id')
            date_str = request.POST.get('selected_date', '')
            DoctorAppointmentManifest.objects.filter(
                id=app_id, profile=hospital_config
            ).update(appointment_status='checked_in')
            return redirect(f"{request.path}?date={date_str}" if date_str else 'appointments_manifest_view')

        # 3. Cancel / Remove Appointment
        elif action_type == 'cancel_appointment':
            app_id = request.POST.get('appointment_id')
            date_str = request.POST.get('selected_date', '')
            DoctorAppointmentManifest.objects.filter(
                id=app_id, profile=hospital_config
            ).update(appointment_status='cancelled')
            return redirect(f"{request.path}?date={date_str}" if date_str else 'appointments_manifest_view')
    if context.get('current_session_role') == 'doctor':
        today_date = timezone.localtime(timezone.now()).date()
        current_doctor = context.get('current_staff_card')

        # Mark appointment as completed (moves to History) when Doctor clicks Start Consultation
        start_appt_id = request.GET.get('start_appt')
        if start_appt_id and start_appt_id.isdigit():
            appt_obj = DoctorAppointmentManifest.objects.filter(
                id=int(start_appt_id), profile=hospital_config
            ).select_related('patient').first()
            if appt_obj:
                appt_obj.appointment_status = 'completed'
                appt_obj.save(update_fields=['appointment_status'])
                from urllib.parse import quote
                return redirect(f"/belmedicare/{slug}/consultations/?q={quote(appt_obj.patient.folder_number)}")

        doc_appts = DoctorAppointmentManifest.objects.filter(
            profile=hospital_config,
            appointment_date__gte=today_date
        ).exclude(appointment_status='cancelled').select_related('patient', 'assigned_clinician').order_by('appointment_date', 'time_slot_hour')

        if current_doctor:
            doc_appts = doc_appts.filter(assigned_clinician=current_doctor)

        active_count = 0
        history_count = 0
        for app in doc_appts:
            if app.appointment_status == 'completed':
                history_count += 1
            else:
                active_count += 1
            triage = NursingStationIntake.objects.filter(
                profile=hospital_config, patient=app.patient
            ).order_by('-recorded_at').first()
            app.latest_bp = triage.blood_pressure if (triage and triage.blood_pressure) else "--/--"
            app.latest_temp = f"{triage.body_temperature_celsius}°C" if (triage and triage.body_temperature_celsius) else "--"
            app.latest_weight = f"{triage.weight}kg" if (triage and triage.weight) else "--"

        context['doctor_appointments_list'] = doc_appts
        context['active_appts_count'] = active_count
        context['history_appts_count'] = history_count
        context['today_date'] = today_date
        return render(request, 'belmedicare/doctor_appointments.html', context)

    import json
    today_date = timezone.localtime(timezone.now()).date()
    selected_date_str = request.GET.get('date', '').strip() or today_date.strftime("%Y-%m-%d")

    all_appointments = DoctorAppointmentManifest.objects.filter(
        profile=hospital_config
    ).exclude(
        appointment_status='cancelled'
    ).select_related('patient', 'assigned_clinician').order_by('appointment_date', 'time_slot_hour')

    # Serialize appointments for live calendar highlights & booked slot detection
    appointments_json_list = []
    for app in all_appointments:
        appointments_json_list.append({
            'id': app.id,
            'patient_name': app.patient.patient_full_name,
            'folder_number': app.patient.folder_number,
            'doctor_id': app.assigned_clinician.id,
            'doctor_name': f"Dr. {app.assigned_clinician.staff_full_name}",
            'date': app.appointment_date.strftime("%Y-%m-%d"),
            'time_12h': app.time_slot_hour.strftime("%I:%M %p"),
            'status': app.appointment_status,
            'reason': app.visit_purpose_notes or "Routine checkup",
        })

    # Serialize patients with Folder ID + Age + Gender so duplicate names can be disambiguated cleanly
    patients_qs = PatientEMRProfile.objects.filter(profile=hospital_config).order_by('patient_full_name')
    patients_json_list = []
    for pt in patients_qs:
        age_str = f"{today_date.year - pt.date_of_birth.year} yrs" if pt.date_of_birth else "N/A"
        patients_json_list.append({
            'id': pt.id,
            'name': pt.patient_full_name,
            'folder': pt.folder_number,
            'age': age_str,
            'gender': pt.get_gender_display() if pt.gender else "N/A",
            'phone': pt.patient_phone or "No phone",
        })

    context['doctors_list'] = ClinicalStaffProfile.objects.filter(
        profile=hospital_config, staff_functional_role='doctor'
    ).order_by('staff_full_name')
    context['selected_date_str'] = selected_date_str
    context['appointments_json'] = json.dumps(appointments_json_list)
    context['patients_json'] = json.dumps(patients_json_list)
    context['appointments_list'] = all_appointments.filter(appointment_date=selected_date_str)

    return render(request, 'belmedicare/appointments_manifest.html', context)

# =========================================================================
# 💊 ADMINISTRATIVE PHARMACY HUB: CENTRAL DRUG STOCK INVENTORY CATALOG CONTROL
# =========================================================================
def drug_inventory_view(request, slug=None):
    if not slug: slug = 'belmedicare'
    # 🛑 FIREWALL PASSTHROUGH GATE: Validate custom isolated web sessions
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    # 📥 1. PROCESS INLINE CATALOG ACTIONS (POST CHANNELS)
    if request.method == 'POST':
        action_type = request.POST.get('action_type')

        # PATHWAY A: ADD NEW DRUG RECORD
        if action_type == 'add_new_drug':
            drug_name = request.POST.get('drug_name', '').strip()
            category = request.POST.get('category')
            dosage_form = request.POST.get('dosage_form', '').strip() or "Tablet"
            strength = request.POST.get('strength', '').strip() or None
            price_input = request.POST.get('price', '0.00').strip()
            stock_input = request.POST.get('stock_quantity', '0').strip()
            expiry_date = request.POST.get('expiry_date')
            supplier = request.POST.get('supplier', '').strip() or None

            try:
                price = float(price_input)
            except ValueError:
                price = 0.00

            try:
                stock_quantity = int(stock_input)
            except ValueError:
                stock_quantity = 0

            if drug_name and category and expiry_date:
                DrugStockCatalogMaster.objects.create(
                    profile=hospital_config,
                    drug_name=drug_name,
                    category=category,
                    dosage_form=dosage_form,
                    strength=strength,
                    price=price,
                    stock_quantity=stock_quantity,
                    expiry_date=expiry_date,
                    supplier=supplier
                )
            return redirect('drug_inventory_view', slug=slug)

        # 🟢 PATHWAY B: UPDATE EXISTING DRUG STOCK AND PRICE TIERS (FIXED CRASH)
        elif action_type == 'update_drug_item':
            drug_id = request.POST.get('drug_id')
            edit_price_input = request.POST.get('edit_price', '0.00').strip()
            edit_stock_input = request.POST.get('edit_stock', '0').strip()

            try:
                edit_price = float(edit_price_input)
            except ValueError:
                edit_price = 0.00

            try:
                edit_stock = int(edit_stock_input)
            except ValueError:
                edit_stock = 0

            # Commit updates directly to the targeted catalog row record
            DrugStockCatalogMaster.objects.filter(
                id=drug_id,
                profile=hospital_config
            ).update(
                price=edit_price,
                stock_quantity=edit_stock
            )
            return redirect('drug_inventory_view', slug=slug)

    # 🗑️ 2. DELETION HANDLER SUB-ROUTING PIPELINE
    delete_id = request.GET.get('delete_id')
    if delete_id:
        DrugStockCatalogMaster.objects.filter(id=delete_id, profile=hospital_config).delete()
        return redirect('drug_inventory_view', slug=slug)

    # 🔍 3. LIVE LEDGER FILTRATION ENGINES (GET SEARCH PATHWAYS)
    query = request.GET.get('q', '').strip()
    category_filter = request.GET.get('category', '').strip()

    inventory_items = DrugStockCatalogMaster.objects.filter(profile=hospital_config)

    if query:
        inventory_items = inventory_items.filter(drug_name__icontains=query)
    if category_filter:
        inventory_items = inventory_items.filter(category=category_filter)

    # 📊 4. COMPUTE MODERN ANALYTICS CARDS HIGHLIGHTS METRICS
    all_drugs_catalog = DrugStockCatalogMaster.objects.filter(profile=hospital_config)

    total_drugs_count = all_drugs_catalog.count()
    low_stock_count = all_drugs_catalog.filter(stock_quantity__gt=0, stock_quantity__lt=150).count()
    out_of_stock_count = all_drugs_catalog.filter(stock_quantity=0).count()

    total_valuation = 0.00
    for drug in all_drugs_catalog:
        total_valuation += float(drug.price) * int(drug.stock_quantity)

    context['analytics'] = {
        'total_drugs': total_drugs_count,
        'low_stock': low_stock_count,
        'out_of_stock': out_of_stock_count,
        'total_value': f"{total_valuation:,.2f}"
    }

    context['inventory_registry'] = inventory_items
    return render(request, 'belmedicare/drug_inventory.html', context)


from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from django.contrib.auth import logout as django_logout

def staff_profile_view(request, slug=None, staff_id=None):
    """👤 STAFF PROFILE SETTINGS: View read-only role & edit name, age, sex, phone, and profile picture."""
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    portal_username = request.session.get('portal_auth_user')
    session_role = request.session.get('portal_auth_role', 'admin')

    if staff_id and session_role == 'admin':
        staff_card = get_object_or_404(ClinicalStaffProfile, id=staff_id, profile=hospital_config)
        cred_obj = staff_card.portal_account
    else:
        cred_obj = WebPortalCredential.objects.filter(
            profile=hospital_config,
            portal_username=portal_username
        ).first()

        staff_card = context.get('current_staff_card')
        if not staff_card and cred_obj:
            staff_card, _ = ClinicalStaffProfile.objects.get_or_create(
                profile=hospital_config,
                portal_account=cred_obj,
                defaults={
                    'staff_full_name': portal_username,
                    'staff_functional_role': cred_obj.portal_functional_role,
                    'is_on_duty': True
                }
            )


    profile_saved = False
    if request.method == 'POST':
        new_name = (request.POST.get('staff_full_name') or '').strip()
        age_raw = (request.POST.get('staff_age') or '').strip()
        new_sex = (request.POST.get('staff_gender') or '').strip()
        new_phone = (request.POST.get('staff_phone') or '').strip()
        uploaded_avatar = request.FILES.get('profile_picture_image')

        if staff_card:
            if new_name:
                staff_card.staff_full_name = new_name
            staff_card.staff_age = int(age_raw) if age_raw.isdigit() else None
            staff_card.staff_gender = new_sex if new_sex in ('Male', 'Female') else None
            staff_card.staff_phone = new_phone
            staff_card.save()

        if cred_obj and uploaded_avatar:
            cred_obj.profile_picture_image = uploaded_avatar
            cred_obj.save()

        profile_saved = True

    role_label = (
        cred_obj.get_portal_functional_role_display()
        if cred_obj else (staff_card.get_staff_functional_role_display() if staff_card else session_role.replace('_', ' ').title())
    )

    context.update({
        'staff_card': staff_card,
        'cred_obj': cred_obj,
        'role_label': role_label,
        'profile_saved': profile_saved,
    })
    return render(request, 'belmedicare/staff_profile.html', context)

def admin_patient_portal_accounts_view(request, slug=None):
    """ADMIN & MANAGEMENT PATIENT PORTAL ACCOUNTS"""
    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') not in ['admin', 'management', 'doctor']:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    role = context.get('current_session_role')

    if role not in ['admin', 'management', 'doctor']:
        return redirect('belmedicare_login_portal_view', slug=slug)


    if not hospital_config.allow_patient_portals:
        if role == 'doctor':
            return redirect('doctor_dashboard_view', slug=slug)
        return redirect('belmedicare_index_view', slug=slug)

    feedback_msg = None
    error_msg = None

    if request.method == 'POST':
        action = request.POST.get('portal_admin_action', '')
        if action == 'create_or_update':
            patient_id = request.POST.get('patient_id')
            login_id = (request.POST.get('login_identifier') or '').strip()
            pwd = (request.POST.get('portal_password') or '').strip()
            doctor_id = request.POST.get('assigned_doctor_id')
            instructions = (request.POST.get('doctor_home_instructions') or '').strip()

            patient_obj = PatientEMRProfile.objects.filter(id=patient_id, profile=hospital_config).first()
            doctor_obj = ClinicalStaffProfile.objects.filter(id=doctor_id, profile=hospital_config, staff_functional_role='doctor').first() if doctor_id else None

            if not patient_obj or not login_id or not pwd:
                error_msg = "Please select a patient, enter a Login ID / Phone Number, and set a password."
            else:
                conflict = PatientPortalAccount.objects.filter(
                    profile=hospital_config,
                    login_identifier__iexact=login_id
                ).exclude(patient=patient_obj).exists()
                if conflict:
                    error_msg = f"Login ID '{login_id}' is already assigned to another patient."
                else:
                    PatientPortalAccount.objects.update_or_create(
                        patient=patient_obj,
                        defaults={
                            'profile': hospital_config,
                            'login_identifier': login_id,
                            'portal_password': pwd,
                            'assigned_doctor': doctor_obj,
                            'doctor_home_instructions': instructions or "Record your morning and evening readings daily.",
                            'is_active': True,
                        }
                    )
                    feedback_msg = f"Patient portal account saved for {patient_obj.patient_full_name} (Login: {login_id})."

        elif action == 'toggle_status':
            acct_id = request.POST.get('account_id')
            acct_obj = PatientPortalAccount.objects.filter(id=acct_id, profile=hospital_config).first()
            if acct_obj:
                acct_obj.is_active = not acct_obj.is_active
                acct_obj.save()
                feedback_msg = f"Updated portal access status for {acct_obj.patient.patient_full_name}."

    existing_accounts = PatientPortalAccount.objects.filter(profile=hospital_config).select_related('patient', 'assigned_doctor')
    patients_without_portal = PatientEMRProfile.objects.filter(profile=hospital_config).exclude(
        id__in=existing_accounts.values_list('patient_id', flat=True)
    ).order_by('patient_full_name')
    all_patients = PatientEMRProfile.objects.filter(profile=hospital_config).order_by('patient_full_name')
    doctors_list = ClinicalStaffProfile.objects.filter(profile=hospital_config, staff_functional_role='doctor').order_by('staff_full_name')

    context.update({
        'existing_accounts': existing_accounts,
        'patients_without_portal': patients_without_portal,
        'all_patients': all_patients,
        'doctors_list': doctors_list,
        'feedback_msg': feedback_msg,
        'error_msg': error_msg,
    })
    return render(request, 'belmedicare/admin_patient_accounts.html', context)
def _normalize_ng_whatsapp_phone(raw_phone):
    """Formats Nigerian or international phone numbers into clean WhatsApp digits (e.g. 2349020425819)."""
    digits = "".join(ch for ch in (raw_phone or "") if ch.isdigit())
    if not digits:
        return ""
    if digits.startswith("0") and len(digits) == 11:
        return "234" + digits[1:]
    if len(digits) == 10 and digits[0] in ("7", "8", "9"):
        return "234" + digits
    return digits



def run_groq_patient_vitals_analysis(hospital_config, patient_acct):
    """🤖 GROQ AI CLINICAL MONITOR: Evaluates all 9 home vitals & alerts assigned Doctor on critical spikes"""
    if not getattr(hospital_config, 'allow_ai_vitals_monitor', True):
        return
    import json

    import urllib.request
    from django.conf import settings

    api_key = (getattr(hospital_config, 'groq_api_key', None) or '').strip()
    if not api_key and getattr(hospital_config, 'tenant_identity_id', None):
        other_prof = BelmedicareHospitalProfile.objects.filter(
            tenant_identity_id=hospital_config.tenant_identity_id
        ).exclude(groq_api_key__isnull=True).exclude(groq_api_key="").first()
        if other_prof:
            api_key = other_prof.groq_api_key.strip()
    if not api_key:
        api_key = (getattr(settings, 'GROQ_API_KEY', '') or '').strip()

    patient = patient_acct.patient
    logs = list(
        PatientHomeVitalLog.objects.filter(patient=patient).order_by('-recorded_at')[:10]
    )
    if not logs:
        return

    chronological = list(reversed(logs))
    history_lines = []
    for item in chronological:
        parts = [f"Date: {item.recorded_at.strftime('%Y-%m-%d %H:%M')}"]
        if item.blood_sugar_mgdl is not None:
            parts.append(f"Sugar={item.blood_sugar_mgdl} mg/dL")
        if item.systolic_bp is not None and item.diastolic_bp is not None:
            parts.append(f"BP={item.systolic_bp}/{item.diastolic_bp} mmHg")
        if item.pulse_bpm is not None:
            parts.append(f"Pulse={item.pulse_bpm} bpm")
        if item.temperature_c is not None:
            parts.append(f"Temp={item.temperature_c}°C")
        if item.weight_kg is not None:
            parts.append(f"Weight={item.weight_kg} kg")
        if item.oxygen_saturation_pct is not None:
            parts.append(f"SpO2={item.oxygen_saturation_pct}%")
        if item.respiratory_rate is not None:
            parts.append(f"Resp={item.respiratory_rate}/min")
        if item.pain_level is not None:
            parts.append(f"Pain={item.pain_level}/10")
        if item.peak_flow_lmin is not None:
            parts.append(f"PeakFlow={item.peak_flow_lmin} L/min")
        if item.patient_note:
            parts.append(f"Note='{item.patient_note}'")
        history_lines.append(" | ".join(parts))

    # Resolve latest non-empty reading per vital across logs
    l_sugar = next((v.blood_sugar_mgdl for v in logs if v.blood_sugar_mgdl is not None), None)
    l_bp = next((v for v in logs if v.systolic_bp is not None and v.diastolic_bp is not None), None)
    l_pulse = next((v.pulse_bpm for v in logs if v.pulse_bpm is not None), None)
    l_temp = next((v.temperature_c for v in logs if v.temperature_c is not None), None)
    l_weight = next((v.weight_kg for v in logs if v.weight_kg is not None), None)
    l_spo2 = next((v.oxygen_saturation_pct for v in logs if v.oxygen_saturation_pct is not None), None)
    l_resp = next((v.respiratory_rate for v in logs if v.respiratory_rate is not None), None)
    l_pain = next((v.pain_level for v in logs if v.pain_level is not None), None)
    l_peak = next((v.peak_flow_lmin for v in logs if v.peak_flow_lmin is not None), None)

    summary_items = [
        {
            "key": "sugar",
            "label": "Blood Sugar",
            "value": f"{l_sugar} mg/dL" if l_sugar is not None else "No data",
            "status": ("High" if l_sugar >= 180 else ("Low" if l_sugar < 70 else "Normal")) if l_sugar is not None else "No data",
            "is_abnormal": bool(l_sugar is not None and (l_sugar >= 180 or l_sugar < 70)),
        },
        {
            "key": "bp",
            "label": "Blood Pressure",
            "value": f"{l_bp.systolic_bp}/{l_bp.diastolic_bp} mmHg" if l_bp else "No data",
            "status": ("High" if (l_bp.systolic_bp >= 140 or l_bp.diastolic_bp >= 90) else ("Low" if l_bp.systolic_bp < 90 else "Normal")) if l_bp else "No data",
            "is_abnormal": bool(l_bp and (l_bp.systolic_bp >= 140 or l_bp.diastolic_bp >= 90 or l_bp.systolic_bp < 90)),
        },
        {
            "key": "pulse",
            "label": "Heart Rate",
            "value": f"{l_pulse} bpm" if l_pulse is not None else "No data",
            "status": ("High" if l_pulse > 100 else ("Low" if l_pulse < 55 else "Normal")) if l_pulse is not None else "No data",
            "is_abnormal": bool(l_pulse is not None and (l_pulse > 100 or l_pulse < 55)),
        },
        {
            "key": "temp",
            "label": "Temperature",
            "value": f"{l_temp} °C" if l_temp is not None else "No data",
            "status": ("High" if l_temp >= 38.0 else ("Low" if l_temp < 35.5 else "Normal")) if l_temp is not None else "No data",
            "is_abnormal": bool(l_temp is not None and (l_temp >= 38.0 or l_temp < 35.5)),
        },
        {
            "key": "weight",
            "label": "Weight",
            "value": f"{l_weight} kg" if l_weight is not None else "No data",
            "status": "Stable" if l_weight is not None else "No data",
            "is_abnormal": False,
        },
        {
            "key": "spo2",
            "label": "Oxygen Saturation",
            "value": f"{l_spo2}%" if l_spo2 is not None else "No data",
            "status": ("Low" if l_spo2 < 94 else "Normal") if l_spo2 is not None else "No data",
            "is_abnormal": bool(l_spo2 is not None and l_spo2 < 94),
        },
        {
            "key": "resp",
            "label": "Respiratory Rate",
            "value": f"{l_resp} /min" if l_resp is not None else "No data",
            "status": ("Abnormal" if (l_resp > 22 or l_resp < 12) else "Normal") if l_resp is not None else "No data",
            "is_abnormal": bool(l_resp is not None and (l_resp > 22 or l_resp < 12)),
        },
        {
            "key": "pain",
            "label": "Pain Level",
            "value": f"{l_pain} / 10" if l_pain is not None else "No data",
            "status": ("Severe" if l_pain >= 7 else ("Mild" if l_pain >= 4 else "Normal")) if l_pain is not None else "No data",
            "is_abnormal": bool(l_pain is not None and l_pain >= 7),
        },
        {
            "key": "peak",
            "label": "Peak Flow",
            "value": f"{l_peak} L/min" if l_peak is not None else "No data",
            "status": ("Low" if l_peak < 300 else "Normal") if l_peak is not None else "No data",
            "is_abnormal": bool(l_peak is not None and l_peak < 300),
        },
    ]

    parsed_ai = None
    if api_key:
        prompt = (
            "You are a clinical remote-monitoring AI assistant for a hospital EMR. "
            "Review this patient's chronological home vital signs:\n"
            + "\n".join(history_lines)
            + "\n\nRespond ONLY with valid JSON (no markdown) using these exact keys:\n"
            "{\n"
            '  "alert_needed": true or false,\n'
            '  "severity_level": "warning or critical",\n'
            '  "doctor_clinical_summary": "1-2 concise clinical sentences for the Doctor explaining any abnormal spike or steady upward trend across days."\n'
            "}"
        )
        payload = json.dumps({
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": "Output strict JSON only."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2,
            "max_tokens": 250
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://groq.com",
            data=payload,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": "BelmedicareHMS/1.0"
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw_data = json.loads(resp.read().decode("utf-8"))
            choices_list = raw_data.get("choices") or []
            if choices_list:
                content = choices_list["message"]["content"].strip()
                if content.startswith("```"):
                    content = content.strip("`").replace("json", "", 1).strip()
                parsed_ai = json.loads(content)
        except Exception as exc:
            print("GROQ AI WARNING:", exc)

    if not parsed_ai:
        abnormal_labels = [f"{x['label']} ({x['value']})" for x in summary_items if x["is_abnormal"]]
        parsed_ai = {
            "alert_needed": bool(abnormal_labels),
            "severity_level": "critical" if len(abnormal_labels) >= 2 else "warning",
            "doctor_clinical_summary": (
                f"Home monitoring detected abnormal readings: {', '.join(abnormal_labels)}. Clinical review recommended."
                if abnormal_labels else "Readings within routine home monitoring range."
            )
        }

    # Save all 9 vital summaries onto PatientPortalAccount
    patient_acct.ai_health_summary_json = json.dumps({"items": summary_items})
    patient_acct.save(update_fields=["ai_health_summary_json"])

    # If abnormal spike or rising trend detected, notify ONLY the Doctor
    if parsed_ai.get("alert_needed"):
        target_doc = patient_acct.assigned_doctor or ClinicalStaffProfile.objects.filter(
            profile=hospital_config, staff_functional_role="doctor"
        ).first()
        severity = "critical" if parsed_ai.get("severity_level") == "critical" else "warning"
        summary_msg = (parsed_ai.get("doctor_clinical_summary") or "Elevated home vital trend detected.").strip()

        DoctorAIHealthAlert.objects.create(
            profile=hospital_config,
            patient=patient,
            doctor=target_doc,
            severity_level=severity,
            ai_summary_text=summary_msg,
            is_acknowledged=False
        )





def patient_portal_dashboard_view(request, slug=None):
    """❤️ PATIENT HEALTH PORTAL COCKPIT: Home vitals upload, interactive graphs, lab/scan results & appointments."""
    if not slug:
        slug = 'belmedicare'

    portal_id = request.session.get('patient_portal_id')
    staff_role = request.session.get('portal_auth_role')
    view_patient_id = request.GET.get('view_patient')

    active_tenant = get_object_or_404(BelmedicareHospitalTenant, slug_name=slug)
    hospital_config = BelmedicareHospitalProfile.objects.filter(
        tenant_identity=active_tenant
    ).exclude(hero_title="").first() or get_object_or_404(BelmedicareHospitalProfile, tenant_identity=active_tenant)

    is_doctor_review = False
    if view_patient_id and view_patient_id.isdigit() and 'portal_auth_user' in request.session and staff_role in (
            'doctor', 'admin', 'management'):

        target_pt = get_object_or_404(PatientEMRProfile, id=int(view_patient_id), profile=hospital_config)
        patient_acct = PatientPortalAccount.objects.filter(patient=target_pt, profile=hospital_config).select_related(
            'patient', 'assigned_doctor').first()
        if not patient_acct:
            patient_acct = PatientPortalAccount.objects.create(
                profile=hospital_config,
                patient=target_pt,
                portal_username=target_pt.folder_number.lower().replace('/', '_'),
                portal_password_hash="doctor_preview"
            )
        is_doctor_review = True
    else:
        if not portal_id:
            return redirect('belmedicare_login_portal_view', slug=slug)
        patient_acct = PatientPortalAccount.objects.filter(
            id=portal_id,
            profile=hospital_config,
            is_active=True
        ).select_related('patient', 'assigned_doctor').first()
        if not patient_acct:
            request.session.pop('patient_portal_id', None)
            return redirect('belmedicare_login_portal_view', slug=slug)

    patient = patient_acct.patient

    vital_saved_msg = None

    if request.method == 'POST':
        patient_action = request.POST.get('patient_action', '')

        if patient_action == 'upload_vitals':
            sugar_raw = (request.POST.get('blood_sugar_mgdl') or '').strip()
            sys_raw = (request.POST.get('systolic_bp') or '').strip()
            dia_raw = (request.POST.get('diastolic_bp') or '').strip()
            temp_raw = (request.POST.get('temperature_c') or '').strip()
            pulse_raw = (request.POST.get('pulse_bpm') or '').strip()
            weight_raw = (request.POST.get('weight_kg') or '').strip()
            spo2_raw = (request.POST.get('oxygen_saturation_pct') or '').strip()
            resp_raw = (request.POST.get('respiratory_rate') or '').strip()
            pain_raw = (request.POST.get('pain_level') or '').strip()
            peak_raw = (request.POST.get('peak_flow_lmin') or '').strip()
            note_text = (request.POST.get('patient_note') or '').strip()

            def _to_float(val):
                try:
                    return float(val) if val else None
                except ValueError:
                    return None

            def _to_int(val):
                try:
                    return int(float(val)) if val else None
                except ValueError:
                    return None

            sugar_val = _to_float(sugar_raw)
            sys_val = _to_int(sys_raw)
            dia_val = _to_int(dia_raw)
            temp_val = _to_float(temp_raw)
            pulse_val = _to_int(pulse_raw)
            weight_val = _to_float(weight_raw)
            spo2_val = _to_int(spo2_raw)
            resp_val = _to_int(resp_raw)
            pain_val = _to_int(pain_raw)
            peak_val = _to_int(peak_raw)

            all_vals = (sugar_val, sys_val, dia_val, temp_val, pulse_val, weight_val, spo2_val, resp_val, pain_val, peak_val)
            if any(v is not None for v in all_vals):
                PatientHomeVitalLog.objects.create(
                    profile=hospital_config,
                    patient=patient,
                    blood_sugar_mgdl=sugar_val,
                    systolic_bp=sys_val,
                    diastolic_bp=dia_val,
                    temperature_c=temp_val,
                    pulse_bpm=pulse_val,
                    weight_kg=weight_val,
                    oxygen_saturation_pct=spo2_val,
                    respiratory_rate=resp_val,
                    pain_level=pain_val,
                    peak_flow_lmin=peak_val,
                    patient_note=note_text
                )
                run_groq_patient_vitals_analysis(hospital_config, patient_acct)
                vital_saved_msg = "Your daily readings have been recorded and added to your health chart."


        elif patient_action == 'book_patient_appointment':
            from datetime import datetime
            doc_id = request.POST.get('doctor_id')
            date_str = (request.POST.get('appointment_date') or '').strip()
            time_str = (request.POST.get('time_slot_hour') or '').strip()
            reason_str = (request.POST.get('visit_purpose_notes') or '').strip() or "Home-monitoring follow-up"

            doctor_obj = ClinicalStaffProfile.objects.filter(
                id=doc_id, profile=hospital_config, staff_functional_role='doctor'
            ).first()

            if doctor_obj and date_str and time_str:
                try:
                    parsed_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                except ValueError:
                    parsed_date = timezone.localtime(timezone.now()).date()

                parsed_time = None
                for fmt in ("%I:%M %p", "%H:%M"):
                    try:
                        parsed_time = datetime.strptime(time_str, fmt).time()
                        break
                    except ValueError:
                        continue

                if parsed_time:
                    slot_taken = DoctorAppointmentManifest.objects.filter(
                        profile=hospital_config,
                        assigned_clinician=doctor_obj,
                        appointment_date=parsed_date,
                        time_slot_hour=parsed_time
                    ).exclude(appointment_status='cancelled').exists()

                    if slot_taken:
                        vital_saved_msg = "That time slot is already booked for this doctor. Please choose another hour."
                    else:
                        DoctorAppointmentManifest.objects.create(
                            profile=hospital_config,
                            patient=patient,
                            assigned_clinician=doctor_obj,
                            appointment_date=parsed_date,
                            time_slot_hour=parsed_time,
                            appointment_status='scheduled',
                            visit_purpose_notes=reason_str
                        )
                        vital_saved_msg = f"Follow-up appointment booked with Dr. {doctor_obj.staff_full_name} on {parsed_date:%d %b %Y} at {parsed_time:%I:%M %p}."

        elif patient_action == 'cancel_patient_appointment':
            appt_id = request.POST.get('appointment_id')
            DoctorAppointmentManifest.objects.filter(
                id=appt_id, profile=hospital_config, patient=patient
            ).exclude(appointment_status='completed').update(appointment_status='cancelled')
            vital_saved_msg = "Appointment cancelled."

    recent_vitals = list(
        PatientHomeVitalLog.objects.filter(profile=hospital_config, patient=patient).order_by('-recorded_at')[:14]
    )
    chronological_vitals = list(reversed(recent_vitals))
    latest_sugar = next((v.blood_sugar_mgdl for v in recent_vitals if v.blood_sugar_mgdl is not None), None)
    latest_bp_row = next((v for v in recent_vitals if v.systolic_bp is not None and v.diastolic_bp is not None), None)
    latest_bp = f"{latest_bp_row.systolic_bp}/{latest_bp_row.diastolic_bp}" if latest_bp_row else None
    latest_weight = next((v.weight_kg for v in recent_vitals if v.weight_kg is not None), None)
    latest_temp = next((v.temperature_c for v in recent_vitals if v.temperature_c is not None), None)


    chart_labels = [v.recorded_at.strftime("%b %d") for v in chronological_vitals]
    sugar_series = [v.blood_sugar_mgdl for v in chronological_vitals]
    sys_series = [v.systolic_bp for v in chronological_vitals]
    dia_series = [v.diastolic_bp for v in chronological_vitals]
    temp_series = [v.temperature_c for v in chronological_vitals]
    pulse_series = [v.pulse_bpm for v in chronological_vitals]
    weight_series = [v.weight_kg for v in chronological_vitals]
    spo2_series = [v.oxygen_saturation_pct for v in chronological_vitals]
    resp_series = [v.respiratory_rate for v in chronological_vitals]
    pain_series = [v.pain_level for v in chronological_vitals]
    peak_series = [v.peak_flow_lmin for v in chronological_vitals]

    today_date = timezone.localtime(timezone.now()).date()
    next_appointment = DoctorAppointmentManifest.objects.filter(
        profile=hospital_config,
        patient=patient,
        appointment_date__gte=today_date
    ).exclude(appointment_status='cancelled').order_by('appointment_date', 'time_slot_hour').first()

    all_appointments = DoctorAppointmentManifest.objects.filter(
        profile=hospital_config,
        patient=patient
    ).order_by('-appointment_date', '-time_slot_hour')[:15]

    completed_diagnostics = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        consultation__patient=patient,
        operational_state='completed'
    ).order_by('-logged_at')
    lab_results = completed_diagnostics.exclude(test_investigation_name__startswith='[RAD]')
    scan_results = completed_diagnostics.filter(test_investigation_name__startswith='[RAD]')

    latest_consult = DoctorConsultationSuite.objects.filter(
        profile=hospital_config,
        patient=patient
    ).order_by('-consulted_at').first()

    doctor_notes = DoctorPatientInstructionNote.objects.filter(
        patient=patient
    ).select_related('doctor').order_by('-created_at')[:10]

    doctors_list = ClinicalStaffProfile.objects.filter(
        profile=hospital_config, staff_functional_role='doctor'
    ).order_by('staff_full_name')
    today_iso = today_date.strftime("%Y-%m-%d")
    import json as _json
    default_summary_items = [
        {"key": "sugar", "label": "Blood Sugar", "value": f"{latest_sugar} mg/dL" if latest_sugar is not None else "No data", "status": ("High" if latest_sugar >= 180 else ("Low" if latest_sugar < 70 else "Normal")) if latest_sugar is not None else "No data", "is_abnormal": bool(latest_sugar is not None and (latest_sugar >= 180 or latest_sugar < 70))},
        {"key": "bp", "label": "Blood Pressure", "value": f"{latest_bp} mmHg" if latest_bp else "No data", "status": ("High" if (latest_bp_row.systolic_bp >= 140 or latest_bp_row.diastolic_bp >= 90) else ("Low" if latest_bp_row.systolic_bp < 90 else "Normal")) if latest_bp_row else "No data", "is_abnormal": bool(latest_bp_row and (latest_bp_row.systolic_bp >= 140 or latest_bp_row.diastolic_bp >= 90 or latest_bp_row.systolic_bp < 90))},
        {"key": "pulse", "label": "Heart Rate", "value": "No data", "status": "No data", "is_abnormal": False},
        {"key": "temp", "label": "Temperature", "value": f"{latest_temp} °C" if latest_temp is not None else "No data", "status": ("High" if latest_temp >= 38.0 else ("Low" if latest_temp < 35.5 else "Normal")) if latest_temp is not None else "No data", "is_abnormal": bool(latest_temp is not None and (latest_temp >= 38.0 or latest_temp < 35.5))},
        {"key": "weight", "label": "Weight", "value": f"{latest_weight} kg" if latest_weight is not None else "No data", "status": "Stable" if latest_weight is not None else "No data", "is_abnormal": False},
        {"key": "spo2", "label": "Oxygen Saturation", "value": "No data", "status": "No data", "is_abnormal": False},
        {"key": "resp", "label": "Respiratory Rate", "value": "No data", "status": "No data", "is_abnormal": False},
        {"key": "pain", "label": "Pain Level", "value": "No data", "status": "No data", "is_abnormal": False},
        {"key": "peak", "label": "Peak Flow", "value": "No data", "status": "No data", "is_abnormal": False},
    ]
    ai_summary_items = default_summary_items
    if patient_acct.ai_health_summary_json:
        try:
            loaded = _json.loads(patient_acct.ai_health_summary_json)
            if isinstance(loaded, dict) and loaded.get("items"):
                ai_summary_items = loaded["items"]
        except Exception:
            pass

    context = {
        'hospital_config': hospital_config,
        'patient_acct': patient_acct,
        'is_doctor_review': is_doctor_review,
        'patient': patient,
        'vital_saved_msg': vital_saved_msg,
        'recent_vitals': recent_vitals,
        'latest_sugar': latest_sugar,
        'latest_bp': latest_bp,
        'latest_weight': latest_weight,
        'latest_temp': latest_temp,
        'ai_summary_items': ai_summary_items,
        'chart_labels': chart_labels,
        'sugar_series': sugar_series,
        'sys_series': sys_series,
        'dia_series': dia_series,
        'temp_series': temp_series,
        'pulse_series': pulse_series,
        'weight_series': weight_series,
        'spo2_series': spo2_series,
        'resp_series': resp_series,
        'pain_series': pain_series,
        'peak_series': peak_series,
        'next_appointment': next_appointment,
        'all_appointments': all_appointments,
        'lab_results': lab_results,
        'scan_results': scan_results,
        'latest_consult': latest_consult,
        'doctor_notes': doctor_notes,
        'doctors_list': doctors_list,
        'today_iso': today_iso,
    }

    return render(request, 'belmedicare/patient_portal.html', context)

def patient_portal_logout_view(request, slug=None):
    """🚪 PATIENT PORTAL LOGOUT: Clears isolated patient session safely."""
    if not slug:
        slug = 'belmedicare'
    request.session.pop('patient_portal_id', None)
    request.session.pop('patient_portal_slug', None)
    return redirect('belmedicare_login_portal_view', slug=slug)

def belmedicare_logout_view(request, slug=None):
    """🚪 PORTAL LOGOUT HANDLE: Terminates the multi-tenant session channel securely."""
    if not slug:
        slug = 'belmedicare'

    # Flush all custom multi-tenant tracking keys out of the session cookie completely
    if 'portal_auth_user' in request.session:
        del request.session['portal_auth_user']
    if 'portal_auth_role' in request.session:
        del request.session['portal_auth_role']

    # Completely clear out standard Django auth states if active
    django_logout(request)

    # Reroute them straight back onto your clean entry login channel
    return redirect('belmedicare_login_portal_view', slug=slug)


def ajax_portal_avatar_upload_view(request, slug=None):
    """📸 PORTAL ACTION HUB: Safely stores staff-uploaded avatar assets over an active session channel"""
    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session or request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Unauthorized request matrix'}, status=403)

    uploaded_file = request.FILES.get('avatar_file_upload')
    if not uploaded_file:
        return JsonResponse({'status': 'error', 'message': 'No asset file selected'}, status=400)

    # Resolve active portal credentials matching the logged in user context
    username = request.session['portal_auth_user']
    try:
        credential = WebPortalCredential.objects.get(portal_username=username)

        # Overwrite the image file parameter column natively
        credential.profile_picture_image = uploaded_file
        credential.save()

        return JsonResponse({
            'status': 'success',
            'message': 'Avatar profile picture synchronized successfully!',
            'image_url': credential.profile_picture_image.url
        })
    except WebPortalCredential.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Account target layer missing'}, status=404)


def security_log_view(request, slug=None):
    """🛡️ SECURITY LOG TERMINAL VIEW: Allows security personnel to review log strings and input expense tickets"""
    if not slug: slug = 'belmedicare'
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    # Process instant form submissions directly on the web desk panel layout
    if request.method == 'POST':
        category = request.POST.get('log_category')
        description = request.POST.get('entry_description', '').strip()
        amount = request.POST.get('log_expense_amount', '0')
        meta_data = request.POST.get('log_meta_data', '').strip()  # 🌟 Capturing field data directly

        if description:
            SecurityLogTerminal.objects.create(
                profile=hospital_config,
                log_category=category,
                entry_description=description,
                # Reset currency columns automatically if handling pass credentials
                log_expense_amount=float(amount) if amount and category not in ['visitor', 'handover'] else 0.00,
                log_meta_data=meta_data  # 🌟 Mapping straight to your new database column
            )
            return redirect('security_log_view', slug=slug)

    context['security_logs_list'] = SecurityLogTerminal.objects.filter(profile=hospital_config).order_by('-recorded_at')

    return render(request, 'belmedicare/security_terminal.html', context)


def security_dashboard_view(request, slug=None):
    """📊 SECURITY DECK DASHBOARD VIEW: Processes aggregates and displays security analytics."""
    if not slug: slug = 'belmedicare'
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    # Get current month & year parameters for metric calculations
    from django.utils import timezone
    from django.db.models import Sum
    now = timezone.now()

    # ⛽ Calculate Dynamic Total Monthly Fuel Expenses
    total_fuel = SecurityLogTerminal.objects.filter(
        profile=hospital_config,
        log_category='fuel',
        recorded_at__month=now.month,
        recorded_at__year=now.year
    ).aggregate(total=Sum('log_expense_amount'))['total'] or 0.00

    # 🔧 Calculate Dynamic Total Monthly Maintenance Expenses
    total_maintenance = SecurityLogTerminal.objects.filter(
        profile=hospital_config,
        log_category='maintenance',
        recorded_at__month=now.month,
        recorded_at__year=now.year
    ).aggregate(total=Sum('log_expense_amount'))['total'] or 0.00

    # 🚨 Count Active Incidents Logged This Month
    active_incidents = SecurityLogTerminal.objects.filter(
        profile=hospital_config,
        log_category='incident',
        recorded_at__month=now.month,
        recorded_at__year=now.year
    ).count()

    # 🪪 Count Active Visitor Passes Issued This Month
    active_visitors = SecurityLogTerminal.objects.filter(
        profile=hospital_config,
        log_category='visitor',
        recorded_at__month=now.month,
        recorded_at__year=now.year
    ).count()

    # Inject calculations safely straight into your rendering scope
    context.update({
        'total_fuel_spent': total_fuel,
        'total_maintenance_spent': total_maintenance,
        'active_incidents_count': active_incidents,
        'active_visitor_passes': active_visitors,
        # Pull chronological records to populate dashboard tab tables
        'security_logs_list': SecurityLogTerminal.objects.filter(profile=hospital_config).order_by('-recorded_at')
    })

    return render(request, 'belmedicare/security_dashboard.html', context)


def nurse_dashboard_view(request, slug=None):
    """📊 NURSE HUB COCKPIT DASHBOARD VIEW: Real-time vitals queue, lab/scan results, admissions & appointments."""
    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    today_date = timezone.localtime(timezone.now()).date()

    # 1. Completed Lab Results & Completed Scan Results
    completed_manifest = LaboratoryRadiologyManifest.objects.filter(
        profile=hospital_config,
        operational_state='completed'
    )
    completed_scans = completed_manifest.filter(test_investigation_name__startswith='[RAD]').count()
    critical_labs = completed_manifest.exclude(test_investigation_name__startswith='[RAD]').count()

    # 2. Pending Triage Queue (Patients awaiting nursing vitals — synced with Reception)
    patients_with_vitals = NursingStationIntake.objects.filter(
        profile=hospital_config
    ).values_list('patient_id', flat=True).distinct()
    pending_triage_count = PatientEMRProfile.objects.filter(
        profile=hospital_config
    ).exclude(id__in=patients_with_vitals).count()

    # 3. Active Admitted Inpatients
    active_inpatients_count = InpatientWardAdmission.objects.filter(
        profile=hospital_config,
        is_actively_occupied=True
    ).count()

    # 4. Total Patients & Appointments Today
    total_patients = PatientEMRProfile.objects.filter(profile=hospital_config).count()
    appointments_today = DoctorAppointmentManifest.objects.filter(
        profile=hospital_config,
        appointment_date=today_date
    ).count()

    context.update({
        'critical_labs': critical_labs,
        'completed_scans': completed_scans,
        'pending_triage_count': pending_triage_count,
        'active_inpatients_count': active_inpatients_count,
        'total_patients': total_patients,
        'appointments_today': appointments_today,
    })
    return render(request, 'belmedicare/nurse_dashboard.html', context)

# =========================================================================
# 🧪 ADMINISTRATIVE LABORATORY HUB: CENTRAL TEST INVENTORY CATALOG CONTROL
# =========================================================================
def test_inventory_view(request, slug=None):
    if not slug: slug = 'belmedicare'
    # 🛑 FIREWALL PASSTHROUGH GATE: Validate custom isolated web sessions
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']

    # 📥 1. PROCESS INLINE CATALOG ACTIONS (POST CHANNELS)
    if request.method == 'POST':
        action_type = request.POST.get('action_type')

        # PATHWAY A: ADD NEW INVESTIGATION METHOD RECORD
        if action_type == 'add_new_test_procedure':
            test_name = request.POST.get('test_name', '').strip()
            test_category = request.POST.get('test_category')
            sample_type = request.POST.get('sample_type_required', 'Whole Blood')
            price_input = request.POST.get('base_price', '0.00').strip()
            reference_range = request.POST.get('normal_reference_range', '').strip() or "1 hour"

            try:
                base_price = float(price_input)
            except ValueError:
                base_price = 0.00

            if test_name and test_category:
                DiagnosticTestCatalogMaster.objects.create(
                    profile=hospital_config,
                    test_name=test_name,
                    test_category=test_category,
                    base_price=base_price,
                    normal_reference_range=reference_range,
                    sample_type_required=sample_type
                )
            return redirect('test_inventory_view', slug=slug)

        # PATHWAY B: UPDATE EXISTING CATALOG ENTRY RECORD PRICES
        elif action_type == 'update_test_procedure_item':
            test_id = request.POST.get('test_id')
            edit_price_input = request.POST.get('edit_base_price', '0.00').strip()
            edit_reference = request.POST.get('edit_reference', '').strip() or "1 hour"

            try:
                edit_price = float(edit_price_input)
            except ValueError:
                edit_price = 0.00

            DiagnosticTestCatalogMaster.objects.filter(
                id=test_id,
                profile=hospital_config
            ).update(
                base_price=edit_price,
                normal_reference_range=edit_reference
            )
            return redirect('test_inventory_view', slug=slug)

    # 🗑️ 2. DELETION HANDLER PIPELINE LINK
    delete_id = request.GET.get('delete_test_id')
    if delete_id:
        DiagnosticTestCatalogMaster.objects.filter(id=delete_id, profile=hospital_config).delete()
        return redirect('test_inventory_view', slug=slug)

    # 🔍 3. LIVE LEDGER FILTRATION ENGINES (GET PATHWAYS)
    query = request.GET.get('q', '').strip()
    category_filter = request.GET.get('category', '').strip()

    test_catalog = DiagnosticTestCatalogMaster.objects.filter(profile=hospital_config)

    if query:
        test_catalog = test_catalog.filter(test_name__icontains=query)
    if category_filter:
        test_catalog = test_catalog.filter(test_category=category_filter)

    # 📊 4. COMPUTE MODERN ANALYTICS DASHBOARD TIERS
    all_tests = DiagnosticTestCatalogMaster.objects.filter(profile=hospital_config)
    total_tests = all_tests.count()

    lab_count = all_tests.exclude(test_category='Radiology').count()
    radio_count = all_tests.filter(test_category='Radiology').count()

    lab_percentage = int((lab_count / total_tests) * 100) if total_tests > 0 else 0
    radio_percentage = int((radio_count / total_tests) * 100) if total_tests > 0 else 0

    total_valuation = 0.00
    for test in all_tests:
        total_valuation += float(test.base_price)

    context['analytics'] = {
        'total_tests': total_tests,
        'lab_count': lab_count,
        'lab_percentage': lab_percentage,
        'radio_count': radio_count,
        'radio_percentage': radio_percentage,
        'total_value': f"{total_valuation:,.2f}"
    }

    context['test_catalog_registry'] = test_catalog
    return render(request, 'belmedicare/test_inventory.html', context)

def doctor_patient_portals_list_view(request, slug=None):
    """👥 DOCTOR & ADMIN DIRECTORY: Lists all patients with an active Patient Health Portal account."""
    if not slug:
        slug = 'belmedicare'

    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') not in ('doctor', 'admin',
                                                                                                    'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    search_q = (request.GET.get('q') or '').strip()

    from django.db.models import Q
    accounts_qs = PatientPortalAccount.objects.filter(
        profile=hospital_config,
        is_active=True
    ).select_related('patient', 'assigned_doctor').order_by('-created_at')

    if search_q:
        accounts_qs = accounts_qs.filter(
            Q(patient__patient_full_name__icontains=search_q) |
            Q(patient__folder_number__icontains=search_q) |
            Q(login_identifier__icontains=search_q)
        )

    context.update({
        'portal_accounts_list': accounts_qs,
        'search_q': search_q,
    })
    return render(request, 'belmedicare/doctor_patient_portals.html', context)



#------ EXCEL PATIENT TEMPLATE DOWNLOAD ROLE GUARD ------#
def patient_excel_template_download_view(request, slug=None):
    """DOWNLOAD SAMPLE EXCEL TEMPLATE FOR PATIENT BULK IM PORT (Admin, Management & Reception)"""
    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') not in ('admin', 'management', 'front_desk', 'reception'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    import io
    import openpyxl
    from django.http import HttpResponse

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Patients_Template"
    ws.append(["Name", "Phone", "Age", "Gender", "Genotype", "Blood Group", "HMO", "Address", "Follow Up"])
    ws.append(["Amina Yusuf", "08031234567", "34", "Female", "AA", "O+", "NHIA", "14 Admiralty Way, Lekki", "Yes"])
    ws.append(["Chinedu Okafor", "", "41", "Male", "AS", "A+", "", "22 Allen Avenue, Ikeja", "No"])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    response = HttpResponse(
        buf.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Belmedicare_Patients_Template.xlsx"'
    return response


def patient_excel_bulk_import_api_view(request, slug=None):
    """📊 AJAX EXCEL INSPECTOR, COLUMN MAPPER & BULK PATIENT CREATOR (Admin & Reception)"""
    import datetime
    import json
    import openpyxl
    from django.http import JsonResponse

    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') not in ('admin',
                                                                                                    'management',
                                                                                                    'front_desk',
                                                                                                    'reception'):
        return JsonResponse({'ok': False, 'error': 'Unauthorized access.'}, status=403)

    if request.method != 'POST':
        return JsonResponse({"ok": False, "error": "POST method required."}, status=405)

    excel_file = request.FILES.get('excel_file')
    if not excel_file:
        return JsonResponse({"ok": False, "error": "Please choose an Excel (.xlsx) file first."})

    try:
        wb = openpyxl.load_workbook(excel_file, data_only=True)
        ws = wb.active
    except Exception as exc:
        return JsonResponse({"ok": False, "error": f"Unable to read Excel file: {exc}"})

    all_rows = list(ws.iter_rows(values_only=True))
    if not all_rows:
        return JsonResponse({"ok": False, "error": "The uploaded Excel sheet is empty."})

    raw_headers = [str(c).strip() if c is not None and str(c).strip() != "" else f"Column_{i + 1}" for i, c in enumerate(all_rows[0])]
    data_rows = all_rows[1:]
    mode = (request.POST.get('mode') or 'inspect').strip()

    if mode == 'inspect':
        guessed_map = {}
        for idx, h in enumerate(raw_headers):
            hl = h.lower()
            if any(k in hl for k in ('folder', 'patient id', 'hosp', 'card')) or hl == 'id':
                guessed_map[str(idx)] = 'folder_number'
            elif any(k in hl for k in ('name', 'patient', 'surname')):
                guessed_map[str(idx)] = 'patient_full_name'
            elif any(k in hl for k in ('phone', 'mobile', 'tel', 'gsm', 'contact')):
                guessed_map[str(idx)] = 'patient_phone'
            elif 'age' in hl:
                guessed_map[str(idx)] = 'age'
            elif any(k in hl for k in ('gender', 'sex')):
                guessed_map[str(idx)] = 'gender'
            elif 'geno' in hl:
                guessed_map[str(idx)] = 'genotype'
            elif 'blood' in hl:
                guessed_map[str(idx)] = 'blood_group'
            elif any(k in hl for k in ('hmo', 'insur', 'nhia', 'scheme')):
                guessed_map[str(idx)] = 'hmo_provider_name'
            elif any(k in hl for k in ('addr', 'street', 'resid', 'location')):
                guessed_map[str(idx)] = 'residential_address'
            elif any(k in hl for k in ('follow', 'portal', 'chronic')):
                guessed_map[str(idx)] = 'follow_up'
            else:
                guessed_map[str(idx)] = ''
        return JsonResponse({"ok": True, "headers": raw_headers, "guessed_map": guessed_map, "total_data_rows": len(data_rows)})
    try:
        col_map = json.loads(request.POST.get('column_map') or '{}')
    except Exception:
        col_map = {}

    create_portals_all = request.POST.get('create_portals_all') == '1'
    active_tenant = get_object_or_404(BelmedicareHospitalTenant, slug_name=slug)
    hospital_config = BelmedicareHospitalProfile.objects.filter(
        tenant_identity=active_tenant
    ).exclude(hero_title="").first() or get_object_or_404(BelmedicareHospitalProfile, tenant_identity=active_tenant)

    if not hospital_config.allow_excel_bulk_import:
        return JsonResponse({"ok": False, "error": "Bulk Excel Importer requires the Premium Plan."}, status=403)

    existing_phones = set(
        p.strip() for p in PatientEMRProfile.objects.filter(profile=hospital_config)
        .exclude(patient_phone__isnull=True).exclude(patient_phone="")
        .values_list('patient_phone', flat=True)
    )
    existing_folders = set(PatientEMRProfile.objects.values_list('folder_number', flat=True))

    seen_phones_in_file = set()
    ready_records = []
    missing_phone_count = 0
    duplicate_phone_count = 0
    blank_name_count = 0

    today = timezone.localtime(timezone.now()).date()
    year_str = str(today.year)
    base_seq = PatientEMRProfile.objects.filter(profile=hospital_config).count() + 1
    valid_blood = {'A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-'}
    valid_geno = {'AA', 'AS', 'SS', 'SC', 'AC'}

    for row in data_rows:
        if not row or all(c is None or str(c).strip() == "" for c in row):
            continue

        extracted = {}
        for col_idx_str, target_field in col_map.items():
            if not target_field:
                continue
            c_idx = int(col_idx_str)
            if c_idx < len(row) and row[c_idx] is not None:
                val_str = str(row[c_idx]).strip()
                if val_str:
                    extracted[target_field] = val_str

        full_name = (extracted.get('patient_full_name') or '').strip()
        if not full_name:
            blank_name_count += 1
            continue

        raw_phone = (extracted.get('patient_phone') or '').strip()
        if raw_phone:
            digits_only = "".join(ch for ch in raw_phone if ch.isdigit())
            if len(digits_only) == 10 and digits_only[0] in ('7', '8', '9'):
                raw_phone = '0' + digits_only
            if raw_phone in existing_phones or raw_phone in seen_phones_in_file:
                duplicate_phone_count += 1
                continue
            seen_phones_in_file.add(raw_phone)
        else:
            missing_phone_count += 1

        custom_folder = (extracted.get('folder_number') or '').strip()
        if custom_folder and custom_folder not in existing_folders:
            folder_id = custom_folder
        else:
            folder_id = f"LAG/{year_str}/{base_seq:03d}"
            while folder_id in existing_folders:
                base_seq += 1
                folder_id = f"LAG/{year_str}/{base_seq:03d}"
            base_seq += 1
        existing_folders.add(folder_id)

        g_raw = (extracted.get('gender') or '').strip().upper()
        gender_val = 'M' if g_raw.startswith('M') else ('F' if g_raw.startswith('F') else None)

        dob_val = None
        age_raw = (extracted.get('age') or '').strip()
        if age_raw:
            try:
                age_int = int(float(age_raw))
                if 0 < age_int < 130:
                    dob_val = datetime.date(today.year - age_int, 1, 1)
            except ValueError:
                pass

        bg_raw = (extracted.get('blood_group') or '').strip().upper()
        bg_val = bg_raw if bg_raw in valid_blood else None

        geno_raw = (extracted.get('genotype') or '').strip().upper()
        geno_val = geno_raw if geno_raw in valid_geno else None

        hmo_val = (extracted.get('hmo_provider_name') or '').strip() or None
        acct_type = 'hmo' if hmo_val else 'private'
        addr_val = (extracted.get('residential_address') or '').strip() or None

        fu_raw = (extracted.get('follow_up') or '').strip().lower()
        is_follow_up = create_portals_all or (fu_raw in ('yes', 'y', 'true', '1', 'follow up', 'followup'))

        ready_records.append({
            "folder_number": folder_id,
            "patient_full_name": full_name,
            "patient_phone": raw_phone or None,
            "gender": gender_val,
            "date_of_birth": dob_val,
            "blood_group": bg_val,
            "genotype": geno_val,
            "account_type": acct_type,
            "hmo_provider_name": hmo_val,
            "residential_address": addr_val,
            "is_follow_up": is_follow_up,
        })

    if mode == 'preview':
        return JsonResponse({
            "ok": True,
            "ready_count": len(ready_records),
            "missing_phone_count": missing_phone_count,
            "duplicate_phone_count": duplicate_phone_count,
            "blank_name_count": blank_name_count,
            "sample_rows": [
                {"folder": r["folder_number"], "name": r["patient_full_name"], "phone": r["patient_phone"] or "Missing Phone (Allowed)", "gender": r["gender"] or "--"}
                for r in ready_records[:5]
            ]
        })
    emr_objects = [
        PatientEMRProfile(
            profile=hospital_config,
            folder_number=r["folder_number"],
            patient_full_name=r["patient_full_name"],
            patient_phone=r["patient_phone"],
            gender=r["gender"],
            date_of_birth=r["date_of_birth"],
            blood_group=r["blood_group"],
            genotype=r["genotype"],
            account_type=r["account_type"],
            hmo_provider_name=r["hmo_provider_name"],
            residential_address=r["residential_address"],
        )
        for r in ready_records
    ]
    PatientEMRProfile.objects.bulk_create(emr_objects, batch_size=500)

    created_patients_by_folder = {
        p.folder_number: p
        for p in PatientEMRProfile.objects.filter(
            profile=hospital_config,
            folder_number__in=[r["folder_number"] for r in ready_records]
        )
    }
    existing_portal_logins = set(
        PatientPortalAccount.objects.filter(profile=hospital_config).values_list('login_identifier', flat=True)
    )

    portal_objects = []
    created_logins_slip = []
    for r in ready_records:
        if r["is_follow_up"] and r["patient_phone"]:
            login_user = r["patient_phone"]
            if login_user not in existing_portal_logins:
                pt_obj = created_patients_by_folder.get(r["folder_number"])
                if pt_obj:
                    existing_portal_logins.add(login_user)
                    portal_objects.append(
                        PatientPortalAccount(
                            profile=hospital_config,
                            patient=pt_obj,
                            login_identifier=login_user,
                            portal_password="Belmed123",
                            is_active=True
                        )
                    )
                    created_logins_slip.append({
                        "name": r["patient_full_name"],
                        "folder": r["folder_number"],
                        "username": login_user,
                        "password": "Belmed123"
                    })

    if portal_objects:
        PatientPortalAccount.objects.bulk_create(portal_objects, batch_size=500)

    return JsonResponse({
        "ok": True,
        "imported_count": len(emr_objects),
        "missing_phone_count": missing_phone_count,
        "duplicate_phone_count": duplicate_phone_count,
        "blank_name_count": blank_name_count,
        "portal_logins": created_logins_slip,
    })


def drug_excel_template_download_view(request, slug=None):
    """📥 DOWNLOAD SAMPLE EXCEL TEMPLATE FOR PHARMACY DRUGS BULK IMPORT (Admin Only)"""
    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') not in ('admin',
                                                                                                    'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    import io
    import openpyxl
    from django.http import HttpResponse

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pharmacy_Drugs_Template"
    ws.append(["Drug Name", "Category", "Form", "Strength", "Price", "Stock", "Expiry Date", "Supplier"])
    ws.append(["Amoxicillin", "Antibiotic", "Capsule", "500mg", "1500", "200", "2028-12-31", "Emzor Pharma"])
    ws.append(["Artemether Lumefantrine", "Antimalarial", "Tablet", "20/120mg", "2200", "150", "2028-06-30", "Swiss Pharma"])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    response = HttpResponse(
        buf.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Belmedicare_Drugs_Template.xlsx"'
    return response


#------ DRUG EXCEL BULK IMPORT ROLE GUARD (ADMIN & MANAGEMENT) ------#
def drug_excel_bulk_import_api_view(request, slug=None):
    """AJAX EXCEL INSPECTOR, COLUMN MAPPER & BULK DRUG CREATOR (Admin & Management)"""
    import datetime
    import decimal
    import json
    import openpyxl
    from django.http import JsonResponse

    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session or request.session.get('portal_auth_role') not in ('admin', 'management'):
        return JsonResponse({"ok": False, "error": "Admin or Management access required."}, status=403)
    if request.method != 'POST':
        return JsonResponse({"ok": False, "error": "POST method required."}, status=405)

    excel_file = request.FILES.get('excel_file')
    if not excel_file:
        return JsonResponse({"ok": False, "error": "Please choose an Excel (.xlsx) file first."})

    try:
        wb = openpyxl.load_workbook(excel_file, data_only=True)
        ws = wb.active
    except Exception as exc:
        return JsonResponse({"ok": False, "error": f"Unable to read Excel file: {exc}"})

    all_rows = list(ws.iter_rows(values_only=True))
    if not all_rows:
        return JsonResponse({"ok": False, "error": "The uploaded Excel sheet is empty."})
    raw_headers = [str(c).strip() if c is not None and str(c).strip() != "" else f"Column_{i + 1}" for i, c in enumerate(all_rows[0])]
    data_rows = all_rows[1:]


    mode = (request.POST.get('mode') or 'inspect').strip()

    if mode == 'inspect':
        guessed_map = {}
        for idx, h in enumerate(raw_headers):
            hl = h.lower().strip()
            if hl in ('name', 'drug', 'drug name', 'medication', 'product', 'item') or 'drug' in hl:
                guessed_map[str(idx)] = 'drug_name'
            elif 'cat' in hl:
                guessed_map[str(idx)] = 'category'
            elif 'form' in hl or 'type' in hl:
                guessed_map[str(idx)] = 'dosage_form'
            elif any(k in hl for k in ('strength', 'mg', 'ml', 'dosage')):
                guessed_map[str(idx)] = 'strength'
            elif any(k in hl for k in ('price', 'cost', 'rate', 'amount', 'selling')):
                guessed_map[str(idx)] = 'price'
            elif any(k in hl for k in ('stock', 'qty', 'quant', 'count', 'unit')):
                guessed_map[str(idx)] = 'stock_quantity'
            elif any(k in hl for k in ('exp', 'date')):
                guessed_map[str(idx)] = 'expiry_date'
            elif any(k in hl for k in ('supp', 'manuf', 'vendor', 'brand')):
                guessed_map[str(idx)] = 'supplier'
            else:
                guessed_map[str(idx)] = ''
        return JsonResponse(
            {"ok": True, "headers": raw_headers, "guessed_map": guessed_map, "total_data_rows": len(data_rows)})
    try:
        col_map = json.loads(request.POST.get('column_map') or '{}')
    except Exception:
        col_map = {}

    active_tenant = get_object_or_404(BelmedicareHospitalTenant, slug_name=slug)
    hospital_config = BelmedicareHospitalProfile.objects.filter(
        tenant_identity=active_tenant
    ).exclude(hero_title="").first() or get_object_or_404(BelmedicareHospitalProfile, tenant_identity=active_tenant)

    if not hospital_config.allow_excel_bulk_import:
        return JsonResponse({"ok": False, "error": "Bulk Excel Importer requires the Premium Plan."}, status=403)

    existing_drugs = set(

        d.strip().lower() for d in DrugStockCatalogMaster.objects.filter(profile=hospital_config)
        .values_list('drug_name', flat=True)
    )
    seen_drugs_in_file = set()
    ready_drugs = []
    duplicate_drug_count = 0
    blank_name_count = 0

    for row in data_rows:
        if not row or all(c is None or str(c).strip() == "" for c in row):
            continue

        extracted = {}
        raw_extracted = {}
        for col_idx_str, target_field in col_map.items():
            if not target_field:
                continue
            c_idx = int(col_idx_str)
            if c_idx < len(row) and row[c_idx] is not None:
                raw_extracted[target_field] = row[c_idx]
                val_str = str(row[c_idx]).strip()
                if val_str:
                    extracted[target_field] = val_str

        drug_name = (extracted.get('drug_name') or '').strip()
        if not drug_name:
            blank_name_count += 1
            continue

        d_key = drug_name.lower()
        if d_key in existing_drugs or d_key in seen_drugs_in_file:
            duplicate_drug_count += 1
            continue
        seen_drugs_in_file.add(d_key)

        cat_val = (extracted.get('category') or 'General').strip()[:50]
        form_val = (extracted.get('dosage_form') or 'Tablet').strip()[:60]
        strength_val = (extracted.get('strength') or '').strip()[:50] or None
        supplier_val = (extracted.get('supplier') or '').strip()[:150] or None

        price_val = decimal.Decimal('0.00')
        p_raw = (extracted.get('price') or '').replace(',', '').replace('₦', '').strip()
        if p_raw:
            try:
                price_val = decimal.Decimal(str(float(p_raw))).quantize(decimal.Decimal('0.01'))
            except Exception:
                pass

        stock_val = 0
        s_raw = (extracted.get('stock_quantity') or '').replace(',', '').strip()
        if s_raw:
            try:
                stock_val = max(0, int(float(s_raw)))
            except Exception:
                pass

        exp_val = None
        raw_exp_obj = raw_extracted.get('expiry_date')
        if isinstance(raw_exp_obj, datetime.datetime):
            exp_val = raw_exp_obj.date()
        elif isinstance(raw_exp_obj, datetime.date):
            exp_val = raw_exp_obj
        else:
            e_str = (extracted.get('expiry_date') or '').strip().split(' ')[0]
            if e_str:
                for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%d-%m-%Y'):
                    try:
                        exp_val = datetime.datetime.strptime(e_str, fmt).date()
                        break
                    except ValueError:
                        continue

        ready_drugs.append({
            "drug_name": drug_name,
            "category": cat_val,
            "dosage_form": form_val,
            "strength": strength_val,
            "price": price_val,
            "stock_quantity": stock_val,
            "expiry_date": exp_val,
            "supplier": supplier_val,
        })

    if mode == 'preview':

        return JsonResponse({
            "ok": True,
            "ready_count": len(ready_drugs),
            "duplicate_count": duplicate_drug_count,
            "blank_name_count": blank_name_count,
            "sample_rows": [
                {
                    "name": d["drug_name"],
                    "category": d["category"],
                    "price": f"₦{d['price']}",
                    "stock": d["stock_quantity"],
                    "expiry": d["expiry_date"].strftime('%Y-%m-%d') if d["expiry_date"] else "-",
                }
                for d in ready_drugs[:5]
            ]
        })

    drug_objects = [
        DrugStockCatalogMaster(
            profile=hospital_config,
            drug_name=d["drug_name"],
            category=d["category"],
            dosage_form=d["dosage_form"],
            strength=d["strength"],
            price=d["price"],
            stock_quantity=d["stock_quantity"],
            expiry_date=d["expiry_date"],
            supplier=d["supplier"],
        )
        for d in ready_drugs
    ]
    DrugStockCatalogMaster.objects.bulk_create(drug_objects, batch_size=500)

    return JsonResponse({
        "ok": True,
        "imported_count": len(drug_objects),
        "duplicate_count": duplicate_drug_count,
        "blank_name_count": blank_name_count,
    })

def admin_staff_accounts_view(request, slug=None):
    """STAFF ACCOUNT CREATOR: Creates linked WebPortalCredential + ClinicalStaffProfile in one step"""
    if not slug:
        slug = 'belmedicare'

    current_role = request.session.get('portal_auth_role')
    if 'portal_auth_user' not in request.session or current_role not in ('admin', 'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    staff_msg = None
    staff_err = None

    if request.method == 'POST':
        action = (request.POST.get('action') or 'create_staff').strip()

        if action == 'create_staff':
            full_name = (request.POST.get('staff_full_name') or '').strip()
            username = (request.POST.get('portal_username') or '').strip()
            password = (request.POST.get('portal_password') or '').strip()
            role = (request.POST.get('staff_functional_role') or 'front_desk').strip()
            phone = (request.POST.get('staff_phone') or '').strip() or None
            gender = (request.POST.get('staff_gender') or '').strip() or None
            license_no = (request.POST.get('medical_license_number') or '').strip() or None
            age_raw = (request.POST.get('staff_age') or '').strip()
            age_val = int(age_raw) if age_raw.isdigit() else None

            has_lab = request.POST.get('has_laboratory_access') == '1'
            has_pharm = request.POST.get('has_pharmacy_access') == '1'
            has_billing = request.POST.get('has_billing_access') == '1'
            has_rad = request.POST.get('has_radiography_access') == '1'
            has_appt = request.POST.get('has_appointments_access') == '1'
            has_wa = request.POST.get('has_whatsapp_broadcast_access') == '1'

            if current_role == 'admin' and role in ('admin', 'management'):
                staff_err = "Only Hospital Management can create Admin or Management accounts."
            elif not full_name or not username or not password:
                staff_err = "Full Name, Portal Username, and Password are required."
            elif WebPortalCredential.objects.filter(portal_username__iexact=username).exists():
                staff_err = f"Username '{username}' is already taken. Please choose another login ID."
            else:
                web_cred = WebPortalCredential.objects.create(
                    profile=hospital_config,
                    portal_username=username,
                    portal_password=password,
                    portal_functional_role=role,
                    has_laboratory_access=has_lab,
                    has_pharmacy_access=has_pharm,
                    has_billing_access=has_billing,
                    has_radiography_access=has_rad,
                    has_appointments_access=has_appt,
                    has_whatsapp_broadcast_access=has_wa,
                )
                ClinicalStaffProfile.objects.create(
                    profile=hospital_config,
                    portal_account=web_cred,
                    staff_full_name=full_name,
                    staff_functional_role=role,
                    staff_phone=phone,
                    staff_gender=gender,
                    staff_age=age_val,
                    medical_license_number=license_no,
                    is_on_duty=True,
                )
                staff_msg = f"Staff account created for {full_name} (Username: {username})."

        elif action == 'toggle_duty':
            staff_id = request.POST.get('staff_id')
            if staff_id and staff_id.isdigit():
                st_obj = ClinicalStaffProfile.objects.filter(id=int(staff_id), profile=hospital_config).first()
                if st_obj:
                    if current_role == 'admin' and st_obj.staff_functional_role in ('admin', 'management'):
                        staff_err = "You do not have permission to modify Management or Admin accounts."
                    else:
                        st_obj.is_on_duty = not st_obj.is_on_duty
                        st_obj.save(update_fields=['is_on_duty'])
                        staff_msg = f"Updated duty status for {st_obj.staff_full_name}."

        elif action == 'delete_staff':
            staff_id = request.POST.get('staff_id')
            if staff_id and staff_id.isdigit():
                st_obj = ClinicalStaffProfile.objects.filter(id=int(staff_id), profile=hospital_config).select_related('portal_account').first()
                if st_obj:
                    if current_role == 'admin' and st_obj.staff_functional_role in ('admin', 'management'):
                        staff_err = "You do not have permission to delete Management or Admin accounts."
                    elif st_obj.portal_account and st_obj.portal_account.portal_username == request.session.get('portal_auth_user'):
                        staff_err = "You cannot delete your own currently logged-in account."
                    else:
                        if st_obj.portal_account:
                            st_obj.portal_account.delete()
                        st_obj.delete()
                        staff_msg = "Staff profile and login credential removed."

    staff_qs = ClinicalStaffProfile.objects.filter(profile=hospital_config).select_related('portal_account').order_by('staff_functional_role', 'staff_full_name')
    if current_role == 'admin':
        staff_qs = staff_qs.exclude(staff_functional_role='management')
        allowed_roles = [r for r in ClinicalStaffProfile.ROLE_MAPPING if r[0] not in ('admin', 'management')]
    else:
        allowed_roles = ClinicalStaffProfile.ROLE_MAPPING

    context.update({
        'staff_list': staff_qs,
        'staff_msg': staff_msg,
        'staff_err': staff_err,
        'role_choices': allowed_roles,
    })
    return render(request, 'belmedicare/admin_staff_accounts.html', context)

def whatsapp_broadcast_view(request, slug=None):
    """📲 ZERO-API-KEY WHATSAPP BROADCAST HUB (Admin, Reception & Permitted Staff)"""
    if not slug:
        slug = 'belmedicare'
    if 'portal_auth_user' not in request.session:
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    if not hospital_config.allow_whatsapp_broadcast:
        return redirect('admin_dashboard_view', slug=slug)

    role = request.session.get('portal_auth_role')
    username = request.session.get('portal_auth_user')

    staff_cred = WebPortalCredential.objects.filter(
        profile=hospital_config,
        portal_username=username
    ).first()
    has_wa_override = bool(staff_cred and staff_cred.has_whatsapp_broadcast_access)

    if role not in ('admin', 'management', 'front_desk') and not has_wa_override:
        return redirect('belmedicare_login_portal_view', slug=slug)

    # Fetch all hospital patients that have a recorded phone number
    patients_with_phone = PatientEMRProfile.objects.filter(
        profile=hospital_config
    ).exclude(patient_phone__isnull=True).exclude(patient_phone="").order_by('-registered_at')

    portal_patient_ids = set(
        PatientPortalAccount.objects.filter(profile=hospital_config, is_active=True)
        .values_list('patient_id', flat=True)
    )

    recipients = []
    for pt in patients_with_phone:
        digits = "".join(ch for ch in (pt.patient_phone or "") if ch.isdigit())
        if len(digits) < 10:
            continue
        if digits.startswith('0') and len(digits) == 11:
            wa_phone = '234' + digits[1:]
        elif digits.startswith('234'):
            wa_phone = digits
        else:
            wa_phone = digits

        recipients.append({
            "id": pt.id,
            "folder": pt.folder_number,
            "name": pt.patient_full_name,
            "display_phone": pt.patient_phone,
            "wa_phone": wa_phone,
            "account_type": pt.account_type,
            "hmo": pt.hmo_provider_name or "Private",
            "is_followup": pt.id in portal_patient_ids,
        })

    context.update({
        'recipients': recipients,
        'has_wa_override': has_wa_override,
    })
    return render(request, 'belmedicare/whatsapp_broadcast.html', context)

def clinical_patients_directory_view(request, slug):
    """🩺 READ-ONLY CLINICAL PATIENT DIRECTORY FOR DOCTORS (SORTS UNOPENED NURSE VITALS FIRST)"""
    from django.db.models import Q, Max
    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    role = context.get('current_session_role')

    if role not in ['doctor', 'admin']:
        return redirect('portal_login_view', slug=slug)

    q = (request.GET.get('q') or '').strip()
    patients_qs = PatientEMRProfile.objects.filter(profile=hospital_config).annotate(
        unopened_vital_at=Max(
            'vitals_history__recorded_at',
            filter=Q(vitals_history__doctor_opened_at__isnull=True)
        ),
        latest_consult_at=Max('consultation_history__consulted_at'),
    )
    if q:
        patients_qs = patients_qs.filter(
            Q(patient_full_name__icontains=q) | Q(folder_number__icontains=q)
        )

    pending_list = []
    regular_list = []
    for p in patients_qs.order_by('-id'):
        needs_consult = bool(
            p.unopened_vital_at and (not p.latest_consult_at or p.unopened_vital_at > p.latest_consult_at)
        )
        p.needs_consultation = needs_consult
        if needs_consult:
            pending_list.append(p)
        else:
            regular_list.append(p)

    pending_list.sort(key=lambda x: x.unopened_vital_at, reverse=True)

    context.update({
        'patients': pending_list + regular_list,
        'search_query': q,
    })
    return render(request, 'belmedicare/clinical_patients.html', context)



# =========================================================================
# [ROSTER ENGINE: STEP 2C] STAFF ROSTER, DUTY & LIVE ATTENDANCE CONTROLLER
# =========================================================================
#------ ROSTER VIEW SECTION 1 OF 3 -----#
def staff_roster_attendance_view(request, slug=None):
    if not slug:
        slug = 'belmedicare'
    role = request.session.get('portal_auth_role')
    if 'portal_auth_user' not in request.session or role not in ('admin', 'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)
    from datetime import datetime, time, timedelta
    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    now_local = timezone.localtime(timezone.now())
    today_date = now_local.date()
    now_time = now_local.time()
    week_param = (request.GET.get('week') or '').strip()
    try:
        ref_date = datetime.strptime(week_param, '%Y-%m-%d').date() if week_param else today_date
    except ValueError:
        ref_date = today_date
    week_start = ref_date - timedelta(days=ref_date.weekday())
    week_end = week_start + timedelta(days=6)
    week_days = [week_start + timedelta(days=i) for i in range(7)]
    SHIFT_WINDOWS = {
        'day':       (time(8, 0),  time(17, 0), 'Day Shift'),
        'night':     (time(17, 0), time(8, 0),  'Night Shift'),
        'call24':    (time(8, 0),  time(8, 0),  '24h Call'),
        'morning':   (time(7, 0),  time(14, 0), 'Morning'),
        'afternoon': (time(14, 0), time(22, 0), 'Afternoon'),
        'off':       (None,        None,        'Off'),
    }
    def _parse_hhmm(val):
        try:
            return datetime.strptime((val or '').strip(), '%H:%M').time()
        except ValueError:
            return None
    def _resolve_shift_window(r_obj):
        if r_obj.shift_type == 'off':
            return None, None, False, 'Off', 'Off Duty'
        def_s, def_e, label = SHIFT_WINDOWS.get(r_obj.shift_type, SHIFT_WINDOWS['day'])
        s_t = r_obj.custom_start_time or def_s
        e_t = r_obj.custom_end_time or def_e
        crosses = (e_t <= s_t)
        return s_t, e_t, crosses, label, f"{s_t:%H:%M} - {e_t:%H:%M}"
    roster_msg = None
    roster_err = None




#------ ROSTER VIEW SECTION 2 OF 3 -----#
    if request.method == 'POST':
        action = (request.POST.get('roster_action') or '').strip()
        if action == 'save_single_shift':
            staff_id = request.POST.get('staff_id')
            shift_date_str = (request.POST.get('shift_date') or '').strip()
            shift_type = (request.POST.get('shift_type') or 'day').strip()
            c_start = _parse_hhmm(request.POST.get('custom_start_time'))
            c_end = _parse_hhmm(request.POST.get('custom_end_time'))
            notes = (request.POST.get('notes') or '').strip() or None
            staff_obj = ClinicalStaffProfile.objects.filter(id=staff_id, profile=hospital_config).first()
            if staff_obj and shift_date_str and shift_type in SHIFT_WINDOWS:
                try:
                    s_date = datetime.strptime(shift_date_str, '%Y-%m-%d').date()
                    if shift_type == 'off':
                        c_start, c_end = None, None
                    StaffDutyRoster.objects.update_or_create(
                        profile=hospital_config, staff=staff_obj, shift_date=s_date,
                        defaults={'shift_type': shift_type, 'custom_start_time': c_start, 'custom_end_time': c_end, 'notes': notes}
                    )
                    roster_msg = f"Updated {staff_obj.staff_full_name} on {s_date:%a, %d %b} to {SHIFT_WINDOWS[shift_type]}."
                except ValueError:
                    roster_err = "Invalid shift date selected."
        elif action == 'manual_clock_in':
            roster_id = request.POST.get('roster_id')
            r_obj = StaffDutyRoster.objects.filter(id=roster_id, profile=hospital_config).first()
            if r_obj and not r_obj.clocked_in_at:
                r_obj.clocked_in_at = timezone.now()
                r_obj.save(update_fields=['clocked_in_at'])
                roster_msg = f"Clocked in {r_obj.staff.staff_full_name} at {now_local:%I:%M %p}."
        elif action == 'auto_balance_week':
            target_role = (request.POST.get('target_role') or 'all').strip()
            shift_pattern = (request.POST.get('shift_pattern') or 'day_night').strip()
            day_s = _parse_hhmm(request.POST.get('day_start_time')) or time(8, 0)
            day_e = _parse_hhmm(request.POST.get('day_end_time')) or time(17, 0)
            try:
                per_day_needed = max(1, int(request.POST.get('shifts_per_day') or 2))
            except ValueError:
                per_day_needed = 2
            pool_qs = ClinicalStaffProfile.objects.filter(profile=hospital_config).exclude(staff_functional_role='management').order_by('staff_full_name')
            if target_role != 'all':
                pool_qs = pool_qs.filter(staff_functional_role=target_role)
            staff_pool = list(pool_qs)
            if not staff_pool:
                roster_err = "No staff found in the selected department to schedule."
            else:
                StaffDutyRoster.objects.filter(profile=hospital_config, staff__in=staff_pool, shift_date__range=(week_start, week_end)).delete()
                shift_counts = {s.id: 0 for s in staff_pool}
                last_shift_by_staff = {yr.staff_id: yr.shift_type for yr in StaffDutyRoster.objects.filter(profile=hospital_config, staff__in=staff_pool, shift_date=week_start - timedelta(days=1))}
                if shift_pattern == 'day_only':
                    shift_rotation = ['day']
                elif shift_pattern == 'three_shift':
                    shift_rotation = ['morning', 'afternoon', 'night']
                else:
                    shift_rotation = ['day', 'night']
                rr_index = 0
                assigned_total = 0
                for d_date in week_days:
                    assigned_today = set()
                    for slot_i in range(per_day_needed):
                        desired_shift = shift_rotation[slot_i % len(shift_rotation)]
                        chosen_staff = None
                        for offset in range(len(staff_pool)):
                            cand = staff_pool[(rr_index + offset) % len(staff_pool)]
                            if cand.id in assigned_today or shift_counts[cand.id] >= 5:
                                continue
                            if last_shift_by_staff.get(cand.id) in ('night', 'call24') and desired_shift in ('day', 'morning', 'call24'):
                                continue
                            chosen_staff = cand
                            rr_index = (rr_index + offset + 1) % len(staff_pool)
                            break
                        if chosen_staff:
                            c_s = day_s if desired_shift == 'day' else None
                            c_e = day_e if desired_shift == 'day' else None
                            StaffDutyRoster.objects.create(profile=hospital_config, staff=chosen_staff, shift_date=d_date, shift_type=desired_shift, custom_start_time=c_s, custom_end_time=c_e)
                            shift_counts[chosen_staff.id] += 1
                            assigned_today.add(chosen_staff.id)
                            last_shift_by_staff[chosen_staff.id] = desired_shift
                            assigned_total += 1
                    for st in staff_pool:
                        if st.id not in assigned_today:
                            StaffDutyRoster.objects.create(profile=hospital_config, staff=st, shift_date=d_date, shift_type='off')
                            last_shift_by_staff[st.id] = 'off'
                roster_msg = f"Auto-Balanced {assigned_total} shifts across {len(staff_pool)} staff (Max 5 shifts/week & 12h rest rule enforced)."



#------ ROSTER VIEW SECTION 3 OF 3 -----#
    todays_rosters = list(StaffDutyRoster.objects.filter(profile=hospital_config, shift_date=today_date).exclude(shift_type='off').select_related('staff'))
    if now_time < time(9, 0):
        overnight_yest = list(StaffDutyRoster.objects.filter(profile=hospital_config, shift_date=today_date - timedelta(days=1), shift_type__in=('night', 'call24')).select_related('staff'))
        todays_rosters = overnight_yest + todays_rosters
    on_duty_now_count = 0
    expected_today_count = len(todays_rosters)
    late_count = 0
    absent_count = 0
    live_duty_rows = []
    for r in todays_rosters:
        s_start, s_end, crosses_mid, s_label, s_hours = _resolve_shift_window(r)
        if crosses_mid:
            is_on_duty_window = (now_time >= s_start) or (now_time < s_end) if r.shift_date == today_date else (now_time < s_end)
        else:
            is_on_duty_window = (r.shift_date == today_date) and (s_start <= now_time < s_end)
        if is_on_duty_window:
            on_duty_now_count += 1
        start_dt = timezone.make_aware(datetime.combine(r.shift_date, s_start), timezone.get_current_timezone())
        end_date = r.shift_date + timedelta(days=1) if crosses_mid else r.shift_date
        end_dt = timezone.make_aware(datetime.combine(end_date, s_end), timezone.get_current_timezone())
        grace_dt = start_dt + timedelta(minutes=30)
        if r.clocked_in_at:
            if r.clocked_in_at > grace_dt:
                status_code, status_label = 'LATE', f"Late ({timezone.localtime(r.clocked_in_at):%H:%M})"
                late_count += 1
            else:
                status_code, status_label = 'IN', 'In'
        else:
            if now_local > end_dt:
                status_code, status_label = 'ABSENT', 'Absent'
                absent_count += 1
            elif now_local > grace_dt:
                status_code, status_label = 'LATE', 'Late'
                late_count += 1
            else:
                status_code, status_label = 'EXPECTED', 'Expected'
        initials = "".join([part for part in (r.staff.staff_full_name or "ST").split()[:2]]).upper()
        live_duty_rows.append({'roster': r, 'staff': r.staff, 'initials': initials, 'role_display': r.staff.get_staff_functional_role_display(), 'shift_label': s_label, 'shift_hours': s_hours, 'is_on_duty_window': is_on_duty_window, 'status_code': status_code, 'status_label': status_label})
    all_staff_qs = ClinicalStaffProfile.objects.filter(profile=hospital_config).exclude(staff_functional_role='management').order_by('staff_full_name')
    roster_lookup = {(wr.staff_id, wr.shift_date): wr for wr in StaffDutyRoster.objects.filter(profile=hospital_config, shift_date__range=(week_start, week_end))}
    weekly_grid_rows = []
    for st in all_staff_qs:
        initials = "".join([part for part in (st.staff_full_name or "ST").split()[:2]]).upper()
        day_cells = []
        active_shifts_week = 0
        for d in week_days:
            matched = roster_lookup.get((st.id, d))
            s_type = matched.shift_type if matched else 'off'
            if s_type != 'off':
                active_shifts_week += 1
            c_s_str = matched.custom_start_time.strftime('%H:%M') if (matched and matched.custom_start_time) else ''
            c_e_str = matched.custom_end_time.strftime('%H:%M') if (matched and matched.custom_end_time) else ''
            day_cells.append({'date': d, 'date_iso': d.strftime('%Y-%m-%d'), 'shift_type': s_type, 'shift_label': SHIFT_WINDOWS[s_type], 'start_hhmm': c_s_str, 'end_hhmm': c_e_str})
        weekly_grid_rows.append({'staff': st, 'initials': initials, 'role_display': st.get_staff_functional_role_display(), 'active_shifts_week': active_shifts_week, 'day_cells': day_cells})
    context.update({'roster_msg': roster_msg, 'roster_err': roster_err, 'today_date': today_date, 'today_iso': today_date.strftime('%Y-%m-%d'), 'week_start': week_start, 'week_end': week_end, 'prev_week_iso': (week_start - timedelta(days=7)).strftime('%Y-%m-%d'), 'next_week_iso': (week_start + timedelta(days=7)).strftime('%Y-%m-%d'), 'this_week_iso': (today_date - timedelta(days=today_date.weekday())).strftime('%Y-%m-%d'), 'week_days': week_days, 'on_duty_now_count': on_duty_now_count, 'expected_today_count': expected_today_count, 'late_count': late_count, 'absent_count': absent_count, 'live_duty_rows': live_duty_rows, 'weekly_grid_rows': weekly_grid_rows, 'all_staff_pool': all_staff_qs, 'role_choices': [r for r in ClinicalStaffProfile.ROLE_MAPPING if r != 'management']})
    return render(request, 'belmedicare/staff_roster.html', context)

#------ PATIENT RECORDS VIEW (ADMIN, MANAGEMENT, RECEPTION ONLY - NO EDIT) ------#
def patient_records_view(request, slug=None):
    if not slug:
        slug = 'belmedicare'
    role = request.session.get('portal_auth_role')
    if 'portal_auth_user' not in request.session or role not in ('admin', 'management', 'front_desk', 'nurse'):
        return redirect('belmedicare_login_portal_view', slug=slug)

    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    query = request.GET.get('q', '').strip()
    if query:
        base_registry = (
            PatientEMRProfile.objects.filter(profile=hospital_config, patient_full_name__icontains=query) |
            PatientEMRProfile.objects.filter(profile=hospital_config, folder_number__icontains=query) |
            PatientEMRProfile.objects.filter(profile=hospital_config, patient_phone__icontains=query)
        ).distinct()
    else:
        base_registry = PatientEMRProfile.objects.filter(profile=hospital_config)
    now_year = timezone.localtime(timezone.now()).year
    records_list = []
    for patient in base_registry:
        patient.patient_age = (now_year - patient.date_of_birth.year) if patient.date_of_birth else "--"
        records_list.append(patient)
    context.update({
        'patients_registry': records_list,
        'total_records_count': len(records_list),
    })
    return render(request, 'belmedicare/patient_records.html', context)



#------ DUTY BOARD STEP 1A: DEDICATED DUTY & TENANT LOGIN LOG VIEW (ADMIN & MANAGEMENT) ------#
def duty_attendance_board_view(request, slug=None):
    if not slug:
        slug = 'belmedicare'
    role = request.session.get('portal_auth_role')
    if 'portal_auth_user' not in request.session or role not in ('admin', 'management'):
        return redirect('belmedicare_login_portal_view', slug=slug)
    from datetime import datetime, time, timedelta
    context = get_hospital_dashboard_context(request, slug)
    hospital_config = context['hospital_config']
    now_local = timezone.localtime(timezone.now())
    today_date = now_local.date()
    now_time = now_local.time()
    active_tab = (request.GET.get('tab') or 'on_duty').strip()
    if active_tab not in ('on_duty', 'expected', 'late', 'absent'):
        active_tab = 'on_duty'
    SHIFT_WINDOWS = {
        'day':       (time(8, 0),  time(17, 0)),
        'night':     (time(17, 0), time(8, 0)),
        'call24':    (time(8, 0),  time(8, 0)),
        'morning':   (time(7, 0),  time(14, 0)),
        'afternoon': (time(14, 0), time(22, 0)),
    }
    todays_rosters = list(StaffDutyRoster.objects.filter(profile=hospital_config, shift_date=today_date).exclude(shift_type='off').select_related('staff'))
    if now_time < time(9, 0):
        overnight_yest = list(StaffDutyRoster.objects.filter(profile=hospital_config, shift_date=today_date - timedelta(days=1), shift_type__in=('night', 'call24')).select_related('staff'))
        todays_rosters = overnight_yest + todays_rosters
    on_duty_list, expected_list, late_list, absent_list = [], [], [], []
    for r in todays_rosters:
        def_s, def_e = SHIFT_WINDOWS.get(r.shift_type, SHIFT_WINDOWS['day'])
        s_start = r.custom_start_time or def_s
        s_end = r.custom_end_time or def_e
        crosses_mid = (s_end <= s_start)
        shift_hours = f"{s_start:%H:%M} - {s_end:%H:%M}"
        if crosses_mid:
            is_on_duty_window = (now_time >= s_start) or (now_time < s_end) if r.shift_date == today_date else (now_time < s_end)
        else:
            is_on_duty_window = (r.shift_date == today_date) and (s_start <= now_time < s_end)
        start_dt = timezone.make_aware(datetime.combine(r.shift_date, s_start), timezone.get_current_timezone())
        end_date = r.shift_date + timedelta(days=1) if crosses_mid else r.shift_date
        end_dt = timezone.make_aware(datetime.combine(end_date, s_end), timezone.get_current_timezone())
        grace_dt = start_dt + timedelta(minutes=30)
        if r.clocked_in_at:
            local_in = timezone.localtime(r.clocked_in_at)
            in_time_str = local_in.strftime('%I:%M %p')
            if r.clocked_in_at > grace_dt:
                status_label, badge_cls, is_late, is_absent = f"Late ({in_time_str})", "late", True, False
            else:
                status_label, badge_cls, is_late, is_absent = f"In ({in_time_str})", "in", False, False
        else:
            in_time_str = "Not logged in"
            if now_local > end_dt:
                status_label, badge_cls, is_late, is_absent = "Absent", "absent", False, True
            elif now_local > grace_dt:
                status_label, badge_cls, is_late, is_absent = "Late (>30m grace)", "late", True, False
            else:
                status_label, badge_cls, is_late, is_absent = "Expected", "expected", False, False
        row = {'name': r.staff.staff_full_name, 'role': r.staff.get_staff_functional_role_display(), 'shift': r.get_shift_type_display(), 'hours': shift_hours, 'login_time': in_time_str, 'status': status_label, 'badge_cls': badge_cls}
        expected_list.append(row)
        if is_on_duty_window:
            on_duty_list.append(row)
        if is_late:
            late_list.append(row)
        if is_absent:
            absent_list.append(row)
    todays_roster_by_staff = {r.staff_id: r for r in todays_rosters}

    day_start = timezone.make_aware(datetime.combine(today_date, time.min), timezone.get_current_timezone())
    day_end = day_start + timedelta(days=1)
    tenant_login_logs = StaffPortalLoginLog.objects.filter(
        profile=hospital_config,
        logged_in_at__gte=day_start,
        logged_in_at__lt=day_end
    ).select_related('staff').order_by('-logged_in_at')


    login_activity_list = []
    for entry in tenant_login_logs:
        local_in = timezone.localtime(entry.logged_in_at)
        matched_r = todays_roster_by_staff.get(entry.staff_id)
        if matched_r:
            def_s, def_e = SHIFT_WINDOWS.get(matched_r.shift_type, SHIFT_WINDOWS['day'])
            s_start = matched_r.custom_start_time or def_s
            s_end = matched_r.custom_end_time or def_e
            shift_hours = f"{s_start:%H:%M} - {s_end:%H:%M}"
            start_dt = timezone.make_aware(datetime.combine(matched_r.shift_date, s_start), timezone.get_current_timezone())
            if entry.logged_in_at > (start_dt + timedelta(minutes=30)):
                st_label, b_cls = "On Roster (Late)", "late"
            else:
                st_label, b_cls = "On Roster (In)", "in"
        else:
            shift_hours = "Unscheduled / Off Duty"
            st_label, b_cls = "Logged In (Off Duty)", "expected"
        login_activity_list.append({'name': entry.staff.staff_full_name, 'role': entry.staff.get_staff_functional_role_display(), 'hours': shift_hours, 'login_time': local_in.strftime('%I:%M %p'), 'status': st_label, 'badge_cls': b_cls})
    tab_map = {'on_duty': on_duty_list, 'expected': expected_list, 'late': late_list, 'absent': absent_list}
    context.update({
        'active_tab': active_tab,
        'selected_rows': tab_map[active_tab],
        'on_duty_count': len(on_duty_list),
        'expected_count': len(expected_list),
        'late_count': len(late_list),
        'absent_count': len(absent_list),
        'login_activity_list': login_activity_list,
        'today_date': today_date,
    })
    return render(request, 'belmedicare/duty_attendance_board.html', context)
