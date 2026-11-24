from django.db import models
from django.contrib.auth.models import User


class DocumentationHmsTenant(models.Model):
    """🔒 ISOLATED SUBSCRIPTION PORTAL IDENTITY VAULT"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="User Account")
    brand_name = models.CharField(max_length=120, unique=True, verbose_name="Brand / Platform Name")
    slug_name = models.SlugField(max_length=120, unique=True,
                                 help_text="Matches your DomainEngine slug (e.g. bluecare)")
    assigned_agent = models.ForeignKey(
        'super_admin.AgentProfile',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='documentation_hms_tenants',
        help_text="The field agent tracking this subscription landing page"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Documentation HMS Tenant"
        verbose_name_plural = "Documentation HMS Tenants"

    def __str__(self):
        return f"{self.brand_name} ({self.slug_name})"


class LandingPageSetting(models.Model):
    """🌐 GLOBAL LANDING PAGE SETTINGS PER SLUG / TENANT (EN + FR)"""
    tenant_identity = models.OneToOneField(
        DocumentationHmsTenant,
        on_delete=models.CASCADE,
        related_name='landing_profile',
        verbose_name="SaaS Identity Link",
        null=True,
        blank=True
    )
    brand_logo = models.ImageField(upload_to="documentation_logos/", blank=True, null=True)
    hero_headline = models.CharField(max_length=250, default="Run Your Whole Hospital From One System")
    hero_headline_fr = models.CharField(max_length=250, blank=True, default="", verbose_name="Hero headline (French)")
    hero_subtext = models.TextField(
        default="Manage patients, doctors, nurses, pharmacy, lab, billing, and appointments in one clean platform.")
    hero_subtext_fr = models.TextField(blank=True, default="", verbose_name="Hero subtext (French)")

    # 📞 Owner Contact Details
    contact_phone = models.CharField(max_length=50, default="+234 901 555 0192")
    contact_whatsapp = models.CharField(max_length=50, default="+234 801 234 5678")
    contact_email = models.EmailField(default="support@bluecare.org")
    owner_pitch_heading = models.CharField(max_length=200, default="Talk to Our Owner")
    owner_pitch_heading_fr = models.CharField(max_length=200, blank=True, default="", verbose_name="Owner pitch heading (French)")
    owner_pitch_subtext = models.CharField(max_length=250, default="Questions? We're here to help you get started.")
    owner_pitch_subtext_fr = models.CharField(max_length=250, blank=True, default="", verbose_name="Owner pitch subtext (French)")

    #------ LIVE DEMO PORTAL LINK (EDITABLE IN DJANGO ADMIN) ------#
    live_demo_url = models.URLField(
        max_length=255,
        default="https://corex.ng",
        blank=True,
        verbose_name="Live Software Demo URL",
        help_text="Link to your live demo hospital login portal (e.g. https://corex.ng)"
    )

    why_choose_us_text = models.TextField(default="HIPAA-grade data security and daily backups.")
    why_choose_us_text_fr = models.TextField(blank=True, default="", verbose_name="Why choose us text (French)")
    support_hours_text = models.CharField(max_length=150, default="Dedicated support line, active 24/7.")
    support_hours_text_fr = models.CharField(max_length=150, blank=True, default="", verbose_name="Support hours text (French)")
    testimonial_quote = models.TextField(
        default="This system cut our admin work by 60%. We onboarded 7 facilities in under 2 weeks.")
    testimonial_author = models.CharField(max_length=150, default="Dr. Chinedu Olumide (Medical Director)")

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Landing Page Visual Deck"
        verbose_name_plural = "Landing Page Visual Decks"

    def __str__(self):
        return f"{self.tenant_identity.brand_name if self.tenant_identity else 'Unlinked'} — Settings"


class SubscriptionPlan(models.Model):
    """💰 DYNAMIC NAIRA PRICING TIERS (EN + FR)"""
    landing_page = models.ForeignKey(LandingPageSetting, on_delete=models.CASCADE, related_name="plans")
    plan_name = models.CharField(max_length=100, help_text="e.g. Basic, Standard, Premium")
    plan_name_fr = models.CharField(max_length=100, blank=True, default="", verbose_name="Plan name (French)")
    monthly_price = models.DecimalField(max_digits=12, decimal_places=2, help_text="Price in Naira (₦)")
    is_most_popular = models.BooleanField(default=False, verbose_name="Highlight as Most Popular")
    sort_order = models.PositiveIntegerField(default=0)
    features_list_text = models.TextField(help_text="Enter each feature point on a new line (e.g. Up to 50 Beds)")
    features_list_text_fr = models.TextField(blank=True, default="", verbose_name="Features list text (French)", help_text="Enter each French feature point on a new line matching the English lines")

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return f"{self.plan_name} (₦{self.monthly_price}/mo)"

    def get_features_list(self):
        return [f.strip() for f in self.features_list_text.split('\n') if f.strip()]

    def get_features_pairs(self):
        en_list = [f.strip() for f in self.features_list_text.split('\n') if f.strip()]
        fr_list = [f.strip() for f in self.features_list_text_fr.split('\n') if f.strip()]
        pairs = []
        for idx, en_item in enumerate(en_list):
            fr_item = fr_list[idx] if idx < len(fr_list) and fr_list[idx] else en_item
            pairs.append({'en': en_item, 'fr': fr_item})
        return pairs


class AdvancedFeaturePillar(models.Model):
    """✨ ADVANCED COMPONENT MATRIX HIGHLIGHT GRID (EN + FR)"""
    landing_page = models.ForeignKey(LandingPageSetting, on_delete=models.CASCADE, related_name="features")
    feature_title = models.CharField(max_length=150, help_text="e.g. AI Monitoring Alerts")
    feature_title_fr = models.CharField(max_length=150, blank=True, default="", verbose_name="Feature title (French)")
    feature_description = models.TextField()
    feature_description_fr = models.TextField(blank=True, default="", verbose_name="Feature description (French)")
    font_awesome_icon_class = models.CharField(max_length=100, default="fa-solid fa-heart-pulse")
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.feature_title


class DocumentationSection(models.Model):
    """📖 STEP-BY-STEP SOFTWARE DOCUMENTATION & SCREENSHOTS (EN + FR)"""
    landing_page = models.ForeignKey(LandingPageSetting, on_delete=models.CASCADE, related_name="docs")
    section_title = models.CharField(max_length=200, help_text="e.g. 1. Reception & Patient Onboarding")
    section_title_fr = models.CharField(max_length=200, blank=True, default="", verbose_name="Section title (French)")
    guide_body = models.TextField(help_text="Detailed explanation of how this module works.")
    guide_body_fr = models.TextField(blank=True, default="", verbose_name="Guide body (French)")
    screenshot_image = models.ImageField(upload_to="documentation_screens/", blank=True, null=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.section_title


class HospitalTestimonial(models.Model):
    """💬 MULTIPLE CLIENT TESTIMONIALS MANAGED IN DJANGO ADMIN (EN + FR)"""
    landing_page = models.ForeignKey(LandingPageSetting, on_delete=models.CASCADE, related_name="testimonials")
    quote_text = models.TextField(help_text="Hospital review or feedback quote.")
    quote_text_fr = models.TextField(blank=True, default="", verbose_name="Quote text (French)")
    author_name = models.CharField(max_length=150, help_text="e.g. Dr. Chinedu Olumide (Medical Director)")
    hospital_location = models.CharField(max_length=150, blank=True, null=True, help_text="e.g. Lagos, Nigeria")
    hospital_location_fr = models.CharField(max_length=150, blank=True, default="", verbose_name="Hospital location (French)")
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.author_name


class SubscriptionInquiryLead(models.Model):
    """📥 INBOUND HOSPITAL SUBSCRIPTION / DEMO REQUESTS"""
    landing_page = models.ForeignKey(LandingPageSetting, on_delete=models.CASCADE, related_name="inquiries")
    hospital_name = models.CharField(max_length=150)
    contact_person = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=50)
    selected_plan = models.CharField(max_length=100, blank=True, null=True)
    message = models.TextField(blank=True, null=True)
    is_contacted = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-submitted_at']

    def __str__(self):
        return f"{self.hospital_name} — {self.selected_plan or 'General Inquiry'}"
