from django.shortcuts import render, get_object_or_404, redirect
from .models import FarmProjectTenant, FarmProjectStoreFront, FarmServiceCategory, FarmProductItem
from django.contrib import messages


def get_farm_context(request, slug=None):
    """🔒 Shared context helper pulling tenant storefront, dynamic catalogs & inventory"""
    tenant_slug = slug if slug else 'farm_project'
    active_tenant = get_object_or_404(FarmProjectTenant, slug_name__iexact=tenant_slug)
    platform_config = get_object_or_404(FarmProjectStoreFront, tenant_identity=active_tenant)

    service_categories = FarmServiceCategory.objects.filter(store=platform_config)
    all_products = FarmProductItem.objects.filter(store=platform_config, is_in_stock=True)

    return {
        'active_tenant': active_tenant,
        'platform_config': platform_config,
        'service_categories': service_categories,
        'all_products': all_products,
    }


def farm_index_view(request, slug=None):
    if not slug:
        slug = 'farm_project'
    context = get_farm_context(request, slug)
    context['featured_products'] = context['all_products'].filter(is_featured_on_home=True)[:6]
    return render(request, 'farm_project/index.html', context)


def farm_services_view(request, slug=None):
    if not slug:
        slug = 'farm_project'
    context = get_farm_context(request, slug)

    cat_slug = request.GET.get('category', 'all').strip().lower()
    products = context['all_products']
    category_heading = 'All Our Services & Harvest Catalog'

    if cat_slug and cat_slug != 'all':
        selected_cat = context['service_categories'].filter(slug__iexact=cat_slug).first()
        if selected_cat:
            products = products.filter(category=selected_cat)
            category_heading = selected_cat.banner_heading or selected_cat.name

    context['products'] = products
    context['active_category'] = cat_slug
    context['category_heading'] = category_heading
    return render(request, 'farm_project/services.html', context)


def farm_export_view(request, slug=None):
    if not slug:
        slug = 'farm_project'
    context = get_farm_context(request, slug)
    context['export_products'] = context['all_products'].filter(delivery_scope__in=['BOTH', 'US_EXPORT'])[:6]
    return render(request, 'farm_project/export.html', context)


def farm_about_view(request, slug=None):
    if not slug:
        slug = 'farm_project'
    context = get_farm_context(request, slug)
    return render(request, 'farm_project/about.html', context)


def farm_contact_view(request, slug=None):
    if not slug:
        slug = 'farm_project'
    context = get_farm_context(request, slug)
    return render(request, 'farm_project/contact.html', context)

# =========================================================================
# 🔐 PRIVATE STORE OWNER PORTAL (ADD/DELETE CATALOGS & ADD PRODUCTS)
# =========================================================================

def farm_admin_login_view(request, slug=None):
    """🔐 Clean password gate for the store owner (isolated from Django Admin)"""
    if not slug:
        slug = 'farm_project'
    context = get_farm_context(request, slug)
    platform_config = context['platform_config']

    session_key = f'farm_owner_auth_{platform_config.slug_name}'
    if request.session.get(session_key):
        return redirect('farm_admin_dashboard_view', slug=platform_config.slug_name)

    if request.method == 'POST':
        entered_password = request.POST.get('admin_password', '').strip()
        if entered_password == platform_config.admin_password:
            request.session[session_key] = True
            return redirect('farm_admin_dashboard_view', slug=platform_config.slug_name)
        else:
            messages.error(request, "Incorrect password. Please try again.")

    return render(request, 'farm_project/admin_login.html', context)


def farm_admin_logout_view(request, slug=None):
    """🚪 Logs the store owner out of her private dashboard"""
    if not slug:
        slug = 'farm_project'
    session_key = f'farm_owner_auth_{slug.lower()}'
    request.session.pop(session_key, None)
    return redirect('farm_admin_login_view', slug=slug)


def farm_admin_dashboard_view(request, slug=None):
    """🛠️ Private Owner Dashboard: Add/Delete Catalogs & Add Products"""
    if not slug:
        slug = 'farm_project'
    context = get_farm_context(request, slug)
    platform_config = context['platform_config']

    session_key = f'farm_owner_auth_{platform_config.slug_name}'
    if not request.session.get(session_key):
        return redirect('farm_admin_login_view', slug=platform_config.slug_name)

    if request.method == 'POST':
        action = request.POST.get('action')

        # 1. ADD NEW CATALOG
        if action == 'add_catalog':
            cat_name = request.POST.get('name', '').strip()
            cat_subtitle = request.POST.get('subtitle', '').strip() or 'Freshly Sourced & Packaged'
            cat_desc = request.POST.get('description', '').strip() or 'Available for Lagos delivery and US export.'
            if cat_name:
                FarmServiceCategory.objects.create(
                    store=platform_config,
                    name=cat_name,
                    subtitle=cat_subtitle,
                    description=cat_desc
                )
                messages.success(request, f"Catalog '{cat_name}' created!")
            return redirect('farm_admin_dashboard_view', slug=platform_config.slug_name)

        # 2. DELETE CATALOG
        elif action == 'delete_catalog':
            cat_id = request.POST.get('category_id')
            cat_obj = FarmServiceCategory.objects.filter(id=cat_id, store=platform_config).first()
            if cat_obj:
                cat_name = cat_obj.name
                cat_obj.delete()
                messages.success(request, f"Catalog '{cat_name}' deleted.")
            return redirect('farm_admin_dashboard_view', slug=platform_config.slug_name)

        # 3. ADD NEW PRODUCT
        elif action == 'add_product':
            prod_name = request.POST.get('product_name', '').strip()
            cat_id = request.POST.get('category_id')
            price_val = request.POST.get('price_naira', '0').strip()
            unit_val = request.POST.get('unit_measure', 'Per Pack').strip()
            origin_val = request.POST.get('farm_origin', 'Nigerian Harvest').strip()
            scope_val = request.POST.get('delivery_scope', 'BOTH')
            desc_val = request.POST.get('short_description', '').strip()
            image_file = request.FILES.get('product_image')
            featured_flag = request.POST.get('is_featured_on_home') == 'on'

            cat_obj = FarmServiceCategory.objects.filter(id=cat_id, store=platform_config).first()
            if prod_name and cat_obj and image_file:
                FarmProductItem.objects.create(
                    store=platform_config,
                    category=cat_obj,
                    product_name=prod_name,
                    price_naira=price_val or 0,
                    unit_measure=unit_val,
                    farm_origin=origin_val,
                    delivery_scope=scope_val,
                    short_description=desc_val or "Freshly harvested and hygienically sealed.",
                    product_image=image_file,
                    is_featured_on_home=featured_flag,
                    is_in_stock=True
                )
                messages.success(request, f"Product '{prod_name}' added to {cat_obj.name}!")
            else:
                messages.error(request, "Please fill in the product name, select a catalog, and upload a photo.")
            return redirect('farm_admin_dashboard_view', slug=platform_config.slug_name)

    return render(request, 'farm_project/admin_dashboard.html', context)

