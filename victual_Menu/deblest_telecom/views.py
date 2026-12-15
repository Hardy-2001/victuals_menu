from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import (
    DeblestTelecomTenant,
    DeblestTelecomStoreFront,
    DeblestServiceDivision,
    DeblestProjectShowcase,
)

def get_deblest_context(request, slug=None):
    """🔒 Shared context helper pulling Deblest Enterprise storefront, divisions & deployed projects"""
    tenant_slug = slug if slug else 'deblest'
    active_tenant = get_object_or_404(DeblestTelecomTenant, slug_name__iexact=tenant_slug)
    platform_config = get_object_or_404(DeblestTelecomStoreFront, tenant_identity=active_tenant)

    service_divisions = DeblestServiceDivision.objects.filter(store=platform_config)
    all_projects = DeblestProjectShowcase.objects.filter(store=platform_config)

    return {
        'active_tenant': active_tenant,
        'platform_config': platform_config,
        'service_divisions': service_divisions,
        'all_projects': all_projects,
    }

def deblest_index_view(request, slug=None):
    """📡 Home Page: Enterprise Telecom, Networking & Power Hero + Alternating Service Pillars + Founder Spotlight"""
    if not slug:
        slug = 'deblest'
    context = get_deblest_context(request, slug)
    context['featured_projects'] = context['all_projects'].filter(is_featured=True)[:6]
    return render(request, 'deblest_telecom/index.html', context)

def deblest_services_view(request, slug=None):
    """⚡ Engineering Services Page: Filterable by Telecom, Networking, Electrical Power & Mentorship"""
    if not slug:
        slug = 'deblest'
    context = get_deblest_context(request, slug)

    div_slug = request.GET.get('division', 'all').strip().lower()
    selected_division = None
    filtered_projects = context['all_projects']

    if div_slug and div_slug != 'all':
        selected_division = context['service_divisions'].filter(slug__iexact=div_slug).first()
        if selected_division:
            filtered_projects = filtered_projects.filter(division=selected_division)

    context['active_division_slug'] = div_slug
    context['selected_division'] = selected_division
    context['filtered_projects'] = filtered_projects
    return render(request, 'deblest_telecom/services.html', context)

def deblest_about_view(request, slug=None):
    """🎓 About Deblest & Executive Founder Profile (Engr. Blessed Oluebube Akudinobi)"""
    if not slug:
        slug = 'deblest'
    context = get_deblest_context(request, slug)
    return render(request, 'deblest_telecom/about.html', context)

def deblest_projects_view(request, slug=None):
    """🏗️ Deployed Telecommunications, Network & Power Projects Portfolio"""
    if not slug:
        slug = 'deblest'
    context = get_deblest_context(request, slug)
    return render(request, 'deblest_telecom/projects.html', context)

def deblest_contact_view(request, slug=None):
    """📞 Lagos Headquarters & Site Survey / Consultation Request"""
    if not slug:
        slug = 'deblest'
    context = get_deblest_context(request, slug)
    return render(request, 'deblest_telecom/contact.html', context)

# =========================================================================
# 🔐 PRIVATE OWNER PORTAL (ADD/DELETE DIVISIONS & PUBLISH FIELD PROJECTS)
# =========================================================================

def deblest_admin_login_view(request, slug=None):
    if not slug:
        slug = 'deblest'
    context = get_deblest_context(request, slug)
    platform_config = context['platform_config']

    session_key = f'deblest_owner_auth_{platform_config.slug_name}'
    if request.session.get(session_key):
        return redirect('deblest_admin_dashboard_view', slug=platform_config.slug_name)

    if request.method == 'POST':
        entered_password = request.POST.get('admin_password', '').strip()
        if entered_password == platform_config.admin_password:
            request.session[session_key] = True
            return redirect('deblest_admin_dashboard_view', slug=platform_config.slug_name)
        messages.error(request, "Incorrect portal password. Please try again.")

    return render(request, 'deblest_telecom/admin_login.html', context)

def deblest_admin_logout_view(request, slug=None):
    if not slug:
        slug = 'deblest'
    session_key = f'deblest_owner_auth_{slug.lower()}'
    request.session.pop(session_key, None)
    return redirect('deblest_admin_login_view', slug=slug)

def deblest_admin_dashboard_view(request, slug=None):
    if not slug:
        slug = 'deblest'
    context = get_deblest_context(request, slug)
    platform_config = context['platform_config']

    session_key = f'deblest_owner_auth_{platform_config.slug_name}'
    if not request.session.get(session_key):
        return redirect('deblest_admin_login_view', slug=platform_config.slug_name)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'add_division':
            div_name = request.POST.get('name', '').strip()
            div_sub = request.POST.get('subtitle', '').strip() or 'Deployment, Setup & Integration'
            div_desc = request.POST.get('description', '').strip()
            div_deliv = request.POST.get('key_deliverables', '').strip() or 'Site Survey • Deployment • Commissioning'
            div_img = request.FILES.get('division_image')
            if div_name and div_desc:
                DeblestServiceDivision.objects.create(
                    store=platform_config,
                    name=div_name,
                    subtitle=div_sub,
                    description=div_desc,
                    key_deliverables=div_deliv,
                    division_image=div_img,
                )
                messages.success(request, f"Service division '{div_name}' added!")
            return redirect('deblest_admin_dashboard_view', slug=platform_config.slug_name)

        elif action == 'delete_division':
            div_id = request.POST.get('division_id')
            div_obj = DeblestServiceDivision.objects.filter(id=div_id, store=platform_config).first()
            if div_obj:
                name_copy = div_obj.name
                div_obj.delete()
                messages.success(request, f"Division '{name_copy}' removed.")
            return redirect('deblest_admin_dashboard_view', slug=platform_config.slug_name)

        elif action == 'add_project':
            title = request.POST.get('project_title', '').strip()
            div_id = request.POST.get('division_id')
            sector = request.POST.get('client_sector', 'Telecoms / Enterprise').strip()
            loc = request.POST.get('location', 'Lagos, Nigeria').strip()
            summary = request.POST.get('summary', '').strip()
            comp_date = request.POST.get('completed_date', '2026').strip()
            proj_img = request.FILES.get('project_image')
            featured = request.POST.get('is_featured') == 'on'

            div_obj = DeblestServiceDivision.objects.filter(id=div_id, store=platform_config).first()
            if title and div_obj and proj_img:
                DeblestProjectShowcase.objects.create(
                    store=platform_config,
                    division=div_obj,
                    project_title=title,
                    client_sector=sector,
                    location=loc,
                    summary=summary or "End-to-end engineering deployment and commissioning.",
                    completed_date=comp_date,
                    project_image=proj_img,
                    is_featured=featured,
                )
                messages.success(request, f"Project '{title}' published!")
            else:
                messages.error(request, "Please provide project title, division, and site photo.")
            return redirect('deblest_admin_dashboard_view', slug=platform_config.slug_name)

    return render(request, 'deblest_telecom/admin_dashboard.html', context)
