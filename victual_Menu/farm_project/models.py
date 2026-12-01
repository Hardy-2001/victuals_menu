from django.db import models
from django.contrib.auth.models import User

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.text import slugify

# =========================================================================
# 🌿 PART 1: MULTI-TENANT ISOLATED IDENTITY VAULTS (AGRO FARM & EXPORT)
# =========================================================================

class FarmProjectTenant(models.Model):
    """
    🗄️ ISOLATED FARM & EXPORT ENTERPRISE IDENTITY VAULT
    Anchors core merchant credentials, unique workspace slugs, and assigned field agents.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="User Account")
    business_name = models.CharField(max_length=120, unique=True, verbose_name="Farm / Export Business Name")
    slug_name = models.SlugField(max_length=120, unique=True, help_text="e.g., greenharvest, lagosagro")

    assigned_agent = models.ForeignKey(
        'super_admin.AgentProfile',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='farm_project_onboarded_tenants',
        help_text="The field agent tracking this farm & export profile registry",
        verbose_name="Assigned Agent"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Farm Project Tenant"
        verbose_name_plural = "Farm Project Tenants"

    def __str__(self):
        return f"{self.business_name} ({self.slug_name})"


class FarmProjectStoreFront(models.Model):
    """
    🌴 NATURAL FARM & EXPORT STOREFRONT CONTROL DECK
    Manages brand logos, hero harvest banners, WhatsApp order phone lines, and farm origin stories.
    """
    tenant_identity = models.OneToOneField(
        FarmProjectTenant,
        on_delete=models.CASCADE,
        related_name='farm_profile',
        verbose_name="SaaS Identity Link"
    )

    # Contact & WhatsApp Checkout Line
    contact_email = models.EmailField(default="orders@farmharvest.ng", verbose_name="Official Support Email")
    whatsapp_number = models.CharField(
        max_length=20,
        default="2348034567891",
        verbose_name="WhatsApp Order Number (International Format without +)",
        help_text="e.g., 2348034567891 — Cart orders will route directly to this WhatsApp line."
    )
    admin_password = models.CharField(
        max_length=100,
        default="farm1234",
        verbose_name="Owner Portal Password",
        help_text="Private password she uses to log into /manage/ to add/delete catalogs and products."
    )

    contact_phone = models.CharField(max_length=50, default="+234 (0) 803 456 7891", verbose_name="Display Phone Line")
    contact_address = models.CharField(max_length=255, default="Lekki-Epe Expressway, Lagos, Nigeria", verbose_name="Lagos Farm Depot Address")
    logo = models.ImageField(upload_to='farm_logos/', blank=True, null=True, verbose_name="Farm Brand Logo")

    # Hero Harvest Showcase (Home Page)
    hero_badge = models.CharField(max_length=100, default="100% Organic Harvest • Lagos & US Export", verbose_name="Top Hero Badge")
    hero_title = models.CharField(max_length=150, default="Pure Nature From Nigerian Soil to Your Table", verbose_name="Hero Main Headline")
    hero_subtitle = models.TextField(
        default="Direct harvest of pure red palm oil, Benue yams, Ijebu garri, smoked bush meat, and authentic handwoven native cloths—delivered across Lagos and exported nationwide to the USA.",
        verbose_name="Hero Subtitle Narrative"
    )
    hero_banner_image = models.ImageField(upload_to='farm_banners/', blank=True, null=True, verbose_name="Hero Palm/Farm Banner Photo")

    # Farm & Export Story (About Page & Home Preview)
    about_headline = models.CharField(max_length=200, default="Rooted in Tradition, Packaged for the World", verbose_name="About Section Headline")
    about_story = models.TextField(
        default="We partner directly with local farmers and traditional weavers across Nigeria to bring unrefined, preservative-free native foods and authentic cultural fabrics to homes in Lagos and diaspora families across the United States.",
        verbose_name="Farm & Export Story"
    )
    about_banner_image = models.ImageField(upload_to='farm_about/', blank=True, null=True, verbose_name="About Harvest Photo")

    # Key Trust Highlights
    stat_farmers = models.CharField(max_length=40, default="120+", verbose_name="Stat: Partner Local Farmers")
    stat_exports = models.CharField(max_length=40, default="850+", verbose_name="Stat: US Cargo Shipments")
    stat_lagos_deliveries = models.CharField(max_length=40, default="4,500+", verbose_name="Stat: Lagos Orders Fulfilled")

    # Social Links
    instagram_url = models.URLField(blank=True, null=True, verbose_name="Instagram URL")
    facebook_url = models.URLField(blank=True, null=True, verbose_name="Facebook URL")

    initialized_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-initialized_at']
        verbose_name = "Farm Storefront Control Deck"
        verbose_name_plural = "Farm Storefront Control Decks"

    @property
    def business_name(self): return self.tenant_identity.business_name

    @property
    def slug_name(self): return self.tenant_identity.slug_name

    def __str__(self):
        return f"{self.tenant_identity.business_name} — Farm Control Deck"


from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.text import slugify


# =========================================================================
# 🗂️ PART 2: DYNAMIC ADMIN-MANAGED SERVICE CATALOGS & PRODUCTS
# =========================================================================

class FarmServiceCategory(models.Model):
    """
    🌿 DYNAMIC CATALOG DIVISIONS (Admin can add, edit, or delete any catalog per store)
    """
    store = models.ForeignKey(FarmProjectStoreFront, on_delete=models.CASCADE, related_name='service_categories')
    name = models.CharField(max_length=100, verbose_name="Catalog Name", help_text="e.g. Farm Products, Native Cloths")
    slug = models.SlugField(max_length=120, blank=True, help_text="Auto-generated if left blank")
    subtitle = models.CharField(max_length=120, default="Freshly Sourced & Packaged", verbose_name="Short Dropdown Subtitle")
    banner_heading = models.CharField(max_length=180, blank=True, verbose_name="Page Banner Headline", help_text="e.g. Fresh Farm Products (Palm Oil, Yam & Garri)")
    description = models.TextField(default="Explore our curated selection available for Lagos delivery and US export.", verbose_name="Catalog Short Description")
    icon_class = models.CharField(max_length=60, default="fa-solid fa-leaf", verbose_name="FontAwesome Icon Class", help_text="e.g. fa-solid fa-wheat-awn, fa-solid fa-shirt")
    display_order = models.PositiveIntegerField(default=1, verbose_name="Sort Order")

    class Meta:
        ordering = ['display_order', 'id']
        unique_together = ('store', 'slug')
        verbose_name = "Service Catalog Category"
        verbose_name_plural = "Service Catalog Categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        if not self.banner_heading:
            self.banner_heading = self.name
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.store.business_name})"


class FarmProductItem(models.Model):
    """
    🌴 FARM PRODUCE, AGRO EXPORT, NATIVE CLOTHS & SPECIALTY CATALOG
    """
    DELIVERY_SCOPE = (
        ('BOTH', 'Lagos Delivery & US Export'),
        ('LAGOS_ONLY', 'Lagos Local Delivery Only'),
        ('US_EXPORT', 'US Export Ready Pack'),
    )

    store = models.ForeignKey(FarmProjectStoreFront, on_delete=models.CASCADE, related_name='farm_products')
    category = models.ForeignKey(
        FarmServiceCategory,
        on_delete=models.CASCADE,
        related_name='products',
        null=True,
        blank=True,
        verbose_name="Our Services Catalog"
    )
    product_name = models.CharField(max_length=150, verbose_name="Item Name", help_text="e.g. 25L Unrefined Red Palm Oil, Handwoven Aso-Oke")
    delivery_scope = models.CharField(max_length=20, choices=DELIVERY_SCOPE, default='BOTH', verbose_name="Shipping / Market Scope")

    price_naira = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Price in Naira (₦)")
    unit_measure = models.CharField(max_length=60, default="Per 5 Liters / Pack", help_text="e.g. 5 Liters Keg, 10 Tubers, 1 Paint Bucket, 5 Yards")
    farm_origin = models.CharField(max_length=100, default="Oyo / Benue Harvest", help_text="e.g. Ondo Red Oil, Benue Yam, Abeokuta Adire")

    product_image = models.ImageField(upload_to='farm_products/', verbose_name="Product Photo")
    short_description = models.TextField(default="Freshly harvested, naturally processed, and hygienically sealed.", verbose_name="Product Description")

    is_featured_on_home = models.BooleanField(default=True, verbose_name="Feature on Home Page")
    is_in_stock = models.BooleanField(default=True, verbose_name="In Stock / Available")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Farm & Native Product"
        verbose_name_plural = "Farm & Native Products"

    def __str__(self):
        try:
            formatted_price = f"{int(self.price_naira):,}"
        except (ValueError, TypeError):
            formatted_price = str(self.price_naira)
        cat_label = self.category.name if self.category else "Uncategorized"
        return f"{self.product_name} (₦{formatted_price}) — {cat_label}"


@receiver(post_save, sender=FarmProjectStoreFront)
def create_default_farm_catalogs(sender, instance, created, **kwargs):
    """🌱 Automatically seeds the 4 starter catalogs whenever a new store is created (Admin can edit/delete any)"""
    if created:
        defaults = [
            {
                'name': 'Farm Products',
                'slug': 'farm-products',
                'subtitle': 'Red Oil, Yam & Garri',
                'banner_heading': 'Fresh Farm Products (Palm Oil, Yam & Garri)',
                'description': 'Unrefined red palm oil, fresh Benue yam tubers, crispy Ijebu garri, and daily staple produce delivered across Lagos.',
                'icon_class': 'fa-solid fa-wheat-awn',
                'display_order': 1,
            },
            {
                'name': 'Agro Export Products',
                'slug': 'agro-export',
                'subtitle': 'US Diaspora Food Packs',
                'banner_heading': 'Agro Export Products (US Diaspora Ready)',
                'description': 'Export-grade dried foodstuffs, sealed spices, and diaspora pantry bundles packaged for smooth US customs clearance.',
                'icon_class': 'fa-solid fa-plane-departure',
                'display_order': 2,
            },
            {
                'name': 'Native Cloths',
                'slug': 'native-cloths',
                'subtitle': 'Aso-Oke, Adire & Fabrics',
                'banner_heading': 'Authentic Native Cloths & Handwoven Fabrics',
                'description': 'Authentic handwoven Aso-Oke, Abeokuta Adire, and traditional cultural fabrics shipped locally and worldwide.',
                'icon_class': 'fa-solid fa-shirt',
                'display_order': 3,
            },
            {
                'name': 'Tree / Bush Meat',
                'slug': 'tree-meat',
                'subtitle': 'Smoked & Dried Specialties',
                'banner_heading': 'Smoked & Dried Tree / Bush Meat',
                'description': 'Hygienically smoked, kiln-dried traditional delicacies sealed to preserve natural aroma and freshness.',
                'icon_class': 'fa-solid fa-fire-burner',
                'display_order': 4,
            },
        ]
        for item in defaults:
            FarmServiceCategory.objects.get_or_create(store=instance, slug=item['slug'], defaults=item)
