from django.shortcuts import render, get_object_or_404
from .models import DocumentationHmsTenant, LandingPageSetting, SubscriptionInquiryLead


def documentation_landing_view(request, slug=None):
    """PUBLIC SUBSCRIPTION, PRICING & DOCUMENTATION PORTAL PER SLUG"""
    if not slug:
        tenant = DocumentationHmsTenant.objects.first()
    else:
        tenant = get_object_or_404(DocumentationHmsTenant, slug_name=slug)

    landing_config = None
    if tenant:
        landing_config, _ = LandingPageSetting.objects.get_or_create(tenant_identity=tenant)

    inquiry_success = False
    if request.method == 'POST' and landing_config:
        hospital_name = (request.POST.get('hospital_name') or '').strip()
        contact_person = (request.POST.get('contact_person') or '').strip()
        phone_number = (request.POST.get('phone_number') or '').strip()
        selected_plan = (request.POST.get('selected_plan') or '').strip()
        message = (request.POST.get('message') or '').strip()

        if hospital_name and contact_person and phone_number:
            SubscriptionInquiryLead.objects.create(
                landing_page=landing_config,
                hospital_name=hospital_name,
                contact_person=contact_person,
                phone_number=phone_number,
                selected_plan=selected_plan,
                message=message,
            )
            inquiry_success = True

    plans = landing_config.plans.all() if landing_config else []
    features = landing_config.features.all() if landing_config else []
    docs = landing_config.docs.all() if landing_config else []
    testimonials = landing_config.testimonials.all() if landing_config else []

    wa_digits = "".join(ch for ch in (landing_config.contact_whatsapp if landing_config else "2348012345678") if ch.isdigit())

    context = {
        'tenant': tenant,
        'landing_config': landing_config,
        'plans': plans,
        'features': features,
        'docs': docs,
        'testimonials': testimonials,
        'wa_digits': wa_digits,
        'inquiry_success': inquiry_success,
    }
    return render(request, 'documentation_hms/landing.html', context)


def full_documentation_view(request, slug=None):
    """Comprehensive feature-by-feature system documentation & live demo portal launcher"""
    if not slug:
        tenant = DocumentationHmsTenant.objects.first()
    else:
        tenant = get_object_or_404(DocumentationHmsTenant, slug_name=slug)

    landing_config = None
    if tenant:
        landing_config, _ = LandingPageSetting.objects.get_or_create(tenant_identity=tenant)

    docs = landing_config.docs.all() if landing_config else []
    features = landing_config.features.all() if landing_config else []
    wa_digits = "".join(ch for ch in (landing_config.contact_whatsapp if landing_config else "2348012345678") if ch.isdigit())

    context = {
        'tenant': tenant,
        'landing_config': landing_config,
        'docs': docs,
        'features': features,
        'wa_digits': wa_digits,
    }
    return render(request, 'documentation_hms/full_documentation.html', context)
