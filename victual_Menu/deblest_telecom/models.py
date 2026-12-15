from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.text import slugify

# =========================================================================
# 📡 PART 1: MULTI-TENANT ISOLATED IDENTITY VAULT (TELECOM & NETWORKING)
# =========================================================================

class DeblestTelecomTenant(models.Model):
    """
    🗄️ ISOLATED TELECOM & NETWORK INFRASTRUCTURE IDENTITY VAULT
    Anchors core enterprise credentials, unique workspace slugs, and assigned field agents.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="User Account")
    business_name = models.CharField(
        max_length=150,
        unique=True,
        default="Deblest Enterprise Nigeria Limited",
        verbose_name="Telecom Enterprise Name"
    )
    slug_name = models.SlugField(
        max_length=120,
        unique=True,
        help_text="e.g., deblest, deblesttelecom"
    )

    assigned_agent = models.ForeignKey(
        'super_admin.AgentProfile',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='deblest_telecom_onboarded_tenants',
        help_text="The field agent tracking this telecom enterprise profile registry",
        verbose_name="Assigned Agent"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Deblest Telecom Tenant"
        verbose_name_plural = "Deblest Telecom Tenants"

    def __str__(self):
        return f"{self.business_name} ({self.slug_name})"





class DeblestTelecomStoreFront(models.Model):
    """
    📡 DEBLEST ENTERPRISE TELECOM & NETWORK INFRASTRUCTURE CONTROL DECK
    Manages company branding, Lagos headquarters details, hero banners,
    and Engr. Blessed Oluebube Akudinobi's executive founder & mentorship profile.
    """
    tenant_identity = models.OneToOneField(
        DeblestTelecomTenant,
        on_delete=models.CASCADE,
        related_name='telecom_profile',
        verbose_name="SaaS Identity Link"
    )

    # Lagos Corporate Contact & WhatsApp Consultation Line
    contact_email = models.EmailField(default="info@deblestenterprise.ng", verbose_name="Official Corporate Email")
    whatsapp_number = models.CharField(
        max_length=20,
        default="2348030000000",
        verbose_name="WhatsApp Consultation Number (International Format without +)",
        help_text="e.g., 2348030000000 — Site survey & project inquiries route directly to this WhatsApp line."
    )
    admin_password = models.CharField(
        max_length=100,
        default="deblest1234",
        verbose_name="Owner Portal Password",
        help_text="Private password used to log into /manage/ to add/delete services and projects."
    )

    contact_phone = models.CharField(max_length=50, default="+234 (0) 803 000 0000", verbose_name="Display Phone Line")
    contact_address = models.CharField(max_length=255, default="Lekki Phase 1, Lagos, Nigeria", verbose_name="Lagos Office Address")
    logo = models.ImageField(upload_to='deblest_logos/', blank=True, null=True, verbose_name="Company Brand Logo")

    # Hero Enterprise Banner (Home Page)
    hero_badge = models.CharField(
        max_length=120,
        default="Telecommunications Deployment • Network Integration • Lagos, Nigeria",
        verbose_name="Top Hero Badge"
    )
    hero_title = models.CharField(
        max_length=160,
        default="Engineering Resilient Telecommunications & Enterprise Network Foundations Across Nigeria",
        verbose_name="Hero Main Headline"
    )
    hero_subtitle = models.TextField(
        default="Deblest Enterprise Nigeria Limited delivers end-to-end telecommunications deployment, RF & fiber integration, structured cabling, enterprise WiFi, and network security engineered for uninterrupted business continuity across Lagos and Nigeria.",
        verbose_name="Hero Subtitle Narrative"
    )
    hero_banner_image = models.ImageField(upload_to='deblest_banners/', blank=True, null=True, verbose_name="Hero Telecom Infrastructure Photo")

    # Executive Founder & Mentor Spotlight (Engr. Blessed Oluebube Akudinobi)
    founder_name = models.CharField(
        max_length=120,
        default="Engr. Blessed Oluebube Akudinobi",
        verbose_name="Founder Full Name"
    )
    founder_title = models.CharField(
        max_length=160,
        default="Founder & Principal Telecommunications Engineer | Mentor & Human Developer",
        verbose_name="Founder Title & Credentials"
    )
    founder_education = models.CharField(
        max_length=160,
        default="B.Eng. Electrical and Electronic Engineering",
        verbose_name="Academic Qualification"
    )
    founder_bio = models.TextField(
        default="Engr. Blessed Oluebube Akudinobi is a seasoned Telecommunications Engineer and a proud graduate of Electrical and Electronic Engineering with deep vertical expertise and broad horizontal mastery across telecommunications systems, RF deployment, fiber optics, and enterprise networking. Beyond technical excellence, he is a dedicated mentor and human developer committed to raising the next generation of Nigerian engineers.",
        verbose_name="Founder Biography & Mentorship Philosophy"
    )
    founder_photo = models.ImageField(upload_to='deblest_founder/', blank=True, null=True, verbose_name="Founder Portrait Photo")

    # Corporate About & Engineering Standards
    about_headline = models.CharField(
        max_length=200,
        default="Built on Precision Engineering, Site Integrity & Human Development",
        verbose_name="About Section Headline"
    )
    about_story = models.TextField(
        default="Headquartered in Lagos, Nigeria, Deblest Enterprise Nigeria Limited partners with telecom operators, corporate offices, estates, and industrial facilities to design, deploy, and integrate high-availability telecommunications and network infrastructure built for long-term reliability.",
        verbose_name="Company Overview"
    )
    about_banner_image = models.ImageField(upload_to='deblest_about/', blank=True, null=True, verbose_name="Network Rack / Field Deployment Photo")

    # Key Engineering Metrics
    stat_deployments = models.CharField(max_length=40, default="150+", verbose_name="Stat: Telecom & Network Deployments")
    stat_uptime = models.CharField(max_length=40, default="99.9%", verbose_name="Stat: Network Availability Standard")
    stat_mentees = models.CharField(max_length=40, default="200+", verbose_name="Stat: Engineers Mentored")

    # Social Links
    linkedin_url = models.URLField(blank=True, null=True, verbose_name="LinkedIn URL")
    instagram_url = models.URLField(blank=True, null=True, verbose_name="Instagram URL")

    initialized_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-initialized_at']
        verbose_name = "Deblest Storefront Control Deck"
        verbose_name_plural = "Deblest Storefront Control Decks"

    @property
    def business_name(self): return self.tenant_identity.business_name

    @property
    def slug_name(self): return self.tenant_identity.slug_name

    def __str__(self):
        return f"{self.tenant_identity.business_name} — Telecom Control Deck"




# =========================================================================
# 🛰️ PART 3: DYNAMIC SERVICE DIVISIONS & DEPLOYED ENGINEERING PROJECTS
# =========================================================================

class DeblestServiceDivision(models.Model):
    """
    ⚡ DYNAMIC ENGINEERING DIVISIONS (Telecom, Networking, Electrical Power & Mentorship)
    """
    store = models.ForeignKey(DeblestTelecomStoreFront, on_delete=models.CASCADE, related_name='service_divisions')
    name = models.CharField(max_length=120, verbose_name="Service Division Name")
    slug = models.SlugField(max_length=140, blank=True)
    subtitle = models.CharField(max_length=140, default="Deployment, Setup & Integration", verbose_name="Dropdown Subtitle")
    banner_heading = models.CharField(max_length=200, blank=True, verbose_name="Page Banner Headline")
    description = models.TextField(verbose_name="Detailed Service Scope")
    key_deliverables = models.CharField(
        max_length=255,
        default="Site Survey • Equipment Installation • Testing & Commissioning",
        verbose_name="Key Technical Deliverables"
    )
    division_image = models.ImageField(upload_to='deblest_services/', blank=True, null=True, verbose_name="Service Visual Photo")
    display_order = models.PositiveIntegerField(default=1, verbose_name="Sort Order")

    class Meta:
        ordering = ['display_order', 'id']
        unique_together = ('store', 'slug')
        verbose_name = "Deblest Service Division"
        verbose_name_plural = "Deblest Service Divisions"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        if not self.banner_heading:
            self.banner_heading = self.name
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.store.business_name})"


class DeblestProjectShowcase(models.Model):
    """
    🏗️ DEPLOYED TELECOM, NETWORK & ELECTRICAL PROJECTS PORTFOLIO
    """
    store = models.ForeignKey(DeblestTelecomStoreFront, on_delete=models.CASCADE, related_name='projects')
    division = models.ForeignKey(
        DeblestServiceDivision,
        on_delete=models.CASCADE,
        related_name='projects',
        null=True,
        blank=True,
        verbose_name="Engineering Division"
    )
    project_title = models.CharField(max_length=160, verbose_name="Project Title")
    client_sector = models.CharField(max_length=100, default="Telecoms / Corporate Enterprise", verbose_name="Client Sector")
    location = models.CharField(max_length=100, default="Victoria Island, Lagos", verbose_name="Project Location in Nigeria")
    summary = models.TextField(verbose_name="Technical Scope & Outcome")
    project_image = models.ImageField(upload_to='deblest_projects/', verbose_name="Project Site Photo")
    is_featured = models.BooleanField(default=True, verbose_name="Feature on Home Page")
    completed_date = models.CharField(max_length=50, default="2026", verbose_name="Completion Year / Status")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Deblest Engineering Project"
        verbose_name_plural = "Deblest Engineering Projects"

    def __str__(self):
        return f"{self.project_title} — {self.location}"


@receiver(post_save, sender=DeblestTelecomStoreFront)
def seed_default_deblest_divisions(sender, instance, created, **kwargs):
    """⚡ Automatically seeds the 4 core engineering pillars for Lagos & Nigeria"""
    if created:
        defaults = [
            {
                'name': 'Telecommunications Deployment & Integration',
                'slug': 'telecom-deployment',
                'subtitle': 'RF Links, Fiber Optic & Base Station Setup',
                'banner_heading': 'Telecommunications Deployment, Setup & Integration in Nigeria',
                'description': 'End-to-end deployment of telecommunications infrastructure including microwave radio links, fiber optic splicing and termination, mast/tower integration, and carrier-grade backhaul commissioning across Lagos and Nigeria.',
                'key_deliverables': 'RF Site Survey • Microwave & Fiber Integration • Link Testing & Commissioning',
                'display_order': 1,
            },
            {
                'name': 'Enterprise Network Infrastructure & Cabling',
                'slug': 'enterprise-networking',
                'subtitle': 'CAT6/Fiber, Switching, WiFi & Security',
                'banner_heading': 'Enterprise Network Design, Structured Cabling & Security',
                'description': 'High-availability LAN/WAN architecture, CAT6/CAT6A and fiber structured cabling, enterprise rack cabinet dressing, seamless commercial WiFi coverage, firewall security, and PoE CCTV surveillance systems.',
                'key_deliverables': 'Structured Cabling • Core Switching & Routing • Enterprise WiFi & Firewall',
                'display_order': 2,
            },
            {
                'name': 'Electrical & Telecom Power Systems',
                'slug': 'electrical-power-systems',
                'subtitle': 'Clean Power, Inverters, Earthing & Rectifiers',
                'banner_heading': 'Electrical Engineering, Backup Power & Site Earthing Solutions',
                'description': 'Engineered power distribution for telecom sites, server rooms, and commercial facilities—covering industrial inverter/solar hybrid systems, ATS panels, surge protection, and low-resistance earthing grids.',
                'key_deliverables': 'Server Room Power • Solar & Hybrid Backup • Earthing & Surge Protection',
                'display_order': 3,
            },
            {
                'name': 'Engineering Mentorship & Human Development',
                'slug': 'mentorship-training',
                'subtitle': 'Hands-On Field Training by Engr. Blessed',
                'banner_heading': 'Technical Mentorship & Human Capacity Development',
                'description': 'Led personally by Engr. Blessed Oluebube Akudinobi, equipping young Nigerian electrical and telecom engineers with practical field deployment skills, career guidance, and industry-ready leadership.',
                'key_deliverables': 'Field Bootcamps • Career Mentorship • Corporate Technical Workshops',
                'display_order': 4,
            },
        ]
        for item in defaults:
            DeblestServiceDivision.objects.get_or_create(store=instance, slug=item['slug'], defaults=item)
