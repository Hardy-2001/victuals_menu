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
    """🌐 GLOBAL LANDING PAGE SETTINGS PER SLUG / TENANT"""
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
    hero_subtext = models.TextField(
        default="Manage patients, doctors, nurses, pharmacy, lab, billing, and appointments in one clean platform.")

    # 📞 Owner Contact Details
    contact_phone = models.CharField(max_length=50, default="+234 901 555 0192")
    contact_whatsapp = models.CharField(max_length=50, default="+234 801 234 5678")
    contact_email = models.EmailField(default="support@bluecare.org")
    owner_pitch_heading = models.CharField(max_length=200, default="Talk to Our Owner")
    owner_pitch_subtext = models.CharField(max_length=250, default="Questions? We're here to help you get started.")

    why_choose_us_text = models.TextField(default="HIPAA-grade data security and daily backups.")
    support_hours_text = models.CharField(max_length=150, default="Dedicated support line, active 24/7.")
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
    """💰 DYNAMIC NAIRA PRICING TIERS"""
    landing_page = models.ForeignKey(LandingPageSetting, on_delete=models.CASCADE, related_name="plans")
    plan_name = models.CharField(max_length=100, help_text="e.g. Basic, Standard, Premium")
    monthly_price = models.DecimalField(max_digits=12, decimal_places=2, help_text="Price in Naira (₦)")
    is_most_popular = models.BooleanField(default=False, verbose_name="Highlight as Most Popular")
    sort_order = models.PositiveIntegerField(default=0)
    features_list_text = models.TextField(help_text="Enter each feature point on a new line (e.g. Up to 50 Beds)")

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return f"{self.plan_name} (₦{self.monthly_price}/mo)"

    def get_features_list(self):
        return [f.strip() for f in self.features_list_text.split('\n') if f.strip()]


class AdvancedFeaturePillar(models.Model):
    """✨ ADVANCED COMPONENT MATRIX HIGHLIGHT GRID"""
    landing_page = models.ForeignKey(LandingPageSetting, on_delete=models.CASCADE, related_name="features")
    feature_title = models.CharField(max_length=150, help_text="e.g. AI Monitoring Alerts")
    feature_description = models.TextField()
    font_awesome_icon_class = models.CharField(max_length=100, default="fa-solid fa-heart-pulse")
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.feature_title


class DocumentationSection(models.Model):
    """📖 STEP-BY-STEP SOFTWARE DOCUMENTATION & SCREENSHOTS"""
    landing_page = models.ForeignKey(LandingPageSetting, on_delete=models.CASCADE, related_name="docs")
    section_title = models.CharField(max_length=200, help_text="e.g. 1. Reception & Patient Onboarding")
    guide_body = models.TextField(help_text="Detailed explanation of how this module works.")
    screenshot_image = models.ImageField(upload_to="documentation_screens/", blank=True, null=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.section_title

class HospitalTestimonial(models.Model):
    """💬 MULTIPLE CLIENT TESTIMONIALS MANAGED IN DJANGO ADMIN"""
    landing_page = models.ForeignKey(LandingPageSetting, on_delete=models.CASCADE, related_name="testimonials")
    quote_text = models.TextField(help_text="Hospital review or feedback quote.")
    author_name = models.CharField(max_length=150, help_text="e.g. Dr. Chinedu Olumide (Medical Director)")
    hospital_location = models.CharField(max_length=150, blank=True, null=True, help_text="e.g. Lagos, Nigeria")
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
