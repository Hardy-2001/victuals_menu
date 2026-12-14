import base64
import hashlib
from cryptography.fernet import Fernet
from django.conf import settings
from django.db import models
from django.contrib.auth.models import User


# =========================================================================
# 🔐 CREDENTIAL ENCRYPTION HELPER (DERIVES KEY FROM DJANGO SECRET_KEY)
# =========================================================================

def _get_cipher():
    """Derives a valid 32-byte URL-safe Fernet key from settings.SECRET_KEY."""
    digest = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(raw_text: str) -> str:
    if not raw_text:
        return ""
    return _get_cipher().encrypt(raw_text.encode()).decode()


def decrypt_secret(cipher_text: str) -> str:
    if not cipher_text:
        return ""
    try:
        return _get_cipher().decrypt(cipher_text.encode()).decode()
    except Exception:
        return cipher_text  # Fallback if already plaintext


# =========================================================================
# 🏢 PART 1: COREX NETAUTO MULTI-TENANT IDENTITY & WORKSPACE PROFILE
# =========================================================================

class NetAutoTenant(models.Model):
    """
    🗄️ ISOLATED COREX NETAUTO ORGANIZATION IDENTITY
    Mirrors Modern9ApparelTenant for seamless DomainEngine subdomain routing.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Workspace Owner")
    organization_name = models.CharField(max_length=120, unique=True, verbose_name="Organization / NOC Name")
    tenant_slug = models.SlugField(max_length=120, unique=True, help_text="e.g., netauto, corex-noc")
    assigned_agent = models.ForeignKey(
        'super_admin.AgentProfile',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='netauto_onboarded_orgs',
        verbose_name="Assigned Field Agent"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "NetAuto Organization Tenant"
        verbose_name_plural = "NetAuto Organization Tenants"

    def __str__(self):
        return str(self.organization_name)


class NetAutoWorkspace(models.Model):
    """
    💎 NETAUTO NOC COMMAND DECK PROFILE
    Controls Demo vs Live execution mode, NOC branding, and voice alarm settings.
    """
    MODE_CHOICES = [
        ('DEMO', 'Interview & Public Demo Mode (Simulated IOS-XE)'),
        ('LIVE', 'Production Live Mode (Real SSH / RESTCONF)'),
    ]

    tenant_identity = models.OneToOneField(
        NetAutoTenant,
        on_delete=models.CASCADE,
        related_name='workspace_profile',
        verbose_name="SaaS Identity Link"
    )
    noc_title = models.CharField(max_length=100, default="COREX NetAuto")
    logo = models.ImageField(upload_to="netauto_logos/", blank=True, null=True)

    execution_mode = models.CharField(max_length=10, choices=MODE_CHOICES, default='DEMO')
    voice_alarm_enabled = models.BooleanField(default=True, verbose_name="Enable Spoken Link-Down Voice Alarms")
    initialized_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-initialized_at']
        verbose_name = "NetAuto Workspace Profile"
        verbose_name_plural = "NetAuto Workspace Profiles"

    @property
    def user(self):
        return self.tenant_identity.user

    @property
    def organization_name(self):
        return self.tenant_identity.organization_name

    @property
    def tenant_slug(self):
        return self.tenant_identity.tenant_slug

    def __str__(self):
        return f"{self.tenant_identity.organization_name} — NetAuto Deck" if self.tenant_identity else "Unlinked NetAuto Deck"



# =========================================================================
# 🖥️ PART 2: MANAGED NETWORK DEVICES & BRANCH LINK HEALTH MONITOR
# =========================================================================

class NetworkDevice(models.Model):
    """
    🔌 MANAGED ROUTER / SWITCH / RADIO GATEWAY INVENTORY
    Stores encrypted SSH & RESTCONF credentials isolated per NetAutoWorkspace.
    """
    DEVICE_TYPE_CHOICES = [
        ('cisco_xe', 'Cisco IOS-XE (Catalyst 9000 / 8000v)'),
        ('cisco_ios', 'Cisco IOS (2960 / 2911 / 4321)'),
        ('mikrotik_routeros', 'MikroTik RouterOS (CCR / RB / CHR)'),
    ]

    ROLE_CHOICES = [
        ('ROUTER', 'Core / Edge Router'),
        ('SWITCH', 'Access / Distribution Switch'),
        ('RADIO', 'Wireless / Point-to-Point Radio Gateway'),
    ]
    PROTOCOL_CHOICES = [
        ('SSH', 'SSH CLI (Netmiko / Paramiko)'),
        ('RESTCONF', 'RESTCONF API (HTTPS / YANG)'),
        ('BOTH', 'Dual-Stack (SSH + RESTCONF)'),
    ]

    workspace = models.ForeignKey(NetAutoWorkspace, on_delete=models.CASCADE, related_name='devices')
    hostname = models.CharField(max_length=100, verbose_name="Device Hostname (e.g., HQ-Core-Cat9K)")
    ip_address = models.CharField(max_length=255, verbose_name="IP Address or Sandbox FQDN")
    device_type = models.CharField(max_length=30, choices=DEVICE_TYPE_CHOICES, default='cisco_xe')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='SWITCH')
    protocol = models.CharField(max_length=15, choices=PROTOCOL_CHOICES, default='BOTH')

    username = models.CharField(max_length=100, default="admin")
    encrypted_password = models.TextField(verbose_name="SSH / RESTCONF Password (Auto-Encrypted)")
    encrypted_secret = models.TextField(blank=True, default="", verbose_name="Enable Secret (Optional)")
    ssh_port = models.PositiveIntegerField(default=22)
    restconf_port = models.PositiveIntegerField(default=443)

    is_simulated = models.BooleanField(
        default=True,
        verbose_name="Simulated Demo Device",
        help_text="Uncheck when pointing to a real Cisco IOS-XE switch/router."
    )
    is_online = models.BooleanField(default=True)
    last_checked = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('workspace', 'hostname')
        ordering = ['role', 'hostname']
        verbose_name = "Managed Network Device"
        verbose_name_plural = "Managed Network Devices"

    def save(self, *args, **kwargs):
        # Encrypt plaintext passwords automatically before writing to database
        if self.encrypted_password and not self.encrypted_password.startswith("gAAAAA"):
            self.encrypted_password = encrypt_secret(self.encrypted_password)
        if self.encrypted_secret and not self.encrypted_secret.startswith("gAAAAA"):
            self.encrypted_secret = encrypt_secret(self.encrypted_secret)
        super().save(*args, **kwargs)

    def get_plain_password(self) -> str:
        return decrypt_secret(self.encrypted_password)

    def get_plain_secret(self) -> str:
        return decrypt_secret(self.encrypted_secret)

    def to_netmiko_dict(self) -> dict:
        """Returns a clean Netmiko ConnectHandler dictionary without extra ORM fields."""
        params = {
            "device_type": self.device_type,
            "host": self.ip_address,
            "username": self.username,
            "password": self.get_plain_password(),
            "port": self.ssh_port,
            "conn_timeout": 20,
            "banner_timeout": 30,
        }
        secret = self.get_plain_secret()
        if secret:
            params["secret"] = secret
        return params

    def __str__(self):
        tag = "SIM" if self.is_simulated else "LIVE"
        return f"[{tag}] {self.hostname} ({self.ip_address})"


class MonitoredLink(models.Model):
    """
    📡 PRTG-STYLE BRANCH & WAN LINK HEALTH MONITOR
    Tracks latency, packet loss, and triggers spoken voice alarms on link down.
    """
    STATUS_CHOICES = [
        ('HEALTHY', 'Healthy (Up)'),
        ('WARNING', 'High Latency (Warning)'),
        ('DOWN', 'Link Down (Critical Alarm)'),
    ]

    workspace = models.ForeignKey(NetAutoWorkspace, on_delete=models.CASCADE, related_name='monitored_links')
    device = models.ForeignKey(NetworkDevice, on_delete=models.SET_NULL, null=True, blank=True, related_name='links')
    branch_name = models.CharField(max_length=100, verbose_name="Link / Branch Name (e.g., Enugu Branch)")
    target_ip = models.CharField(max_length=255, verbose_name="Monitored Gateway / Interface IP")

    tcp_port = models.PositiveIntegerField(
        default=443,
        help_text="TCP port for zero-credential socket probe (e.g., 53 for DNS, 443 for HTTPS, 22 for SSH)"
    )
    is_active = models.BooleanField(default=True, verbose_name="Monitoring Enabled")


    interface_name = models.CharField(max_length=60, default="GigabitEthernet0/0/1")
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='HEALTHY')
    latency_ms = models.FloatField(default=12.4)
    packet_loss_pct = models.FloatField(default=0.0)
    alarm_acknowledged = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['branch_name']
        verbose_name = "Monitored WAN / Branch Link"
        verbose_name_plural = "Monitored WAN / Branch Links"

    def __str__(self):
        return f"{self.branch_name} ({self.target_ip}) — {self.status}"


# =========================================================================
# 📜 PART 3: CONFIGURATION SNAPSHOTS & ENTERPRISE AUDIT LOGS
# =========================================================================

class ConfigBackup(models.Model):
    """
    💾 TIMESTAMPED RUNNING-CONFIG VAULT
    Stores before/after snapshots for Git-style difflib compliance comparison.
    """
    TRIGGER_CHOICES = [
        ('MANUAL', 'On-Demand Manual Backup'),
        ('PRE_CHANGE', 'Automatic Pre-Change Safety Snapshot'),
        ('POST_CHANGE', 'Automatic Post-Change Verified Snapshot'),
    ]

    workspace = models.ForeignKey(NetAutoWorkspace, on_delete=models.CASCADE, related_name='backups')
    device = models.ForeignKey(NetworkDevice, on_delete=models.CASCADE, related_name='backups')
    trigger_type = models.CharField(max_length=20, choices=TRIGGER_CHOICES, default='MANUAL')
    config_text = models.TextField(verbose_name="Full Running Configuration")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Configuration Backup Snapshot"
        verbose_name_plural = "Configuration Backup Snapshots"

    def __str__(self):
        return f"{self.device.hostname} — {self.created_at.strftime('%Y-%m-%d %H:%M:%S')} ({self.trigger_type})"


class AutomationAuditLog(models.Model):
    """
    🛡️ ENTERPRISE CHANGE ACCOUNTABILITY & VERIFICATION LEDGER
    Records who executed each Netmiko/Paramiko/RESTCONF task, commands pushed, and diff output.
    """
    PROTOCOL_USED = [
        ('NETMIKO_SSH', 'Netmiko (SSH CLI)'),
        ('PARAMIKO_SSH', 'Paramiko (Direct SSH)'),
        ('RESTCONF_API', 'RESTCONF (HTTPS / YANG)'),
        ('SIMULATOR', 'Interactive Demo Engine'),
    ]
    STATUS_CHOICES = [
        ('SUCCESS', 'Success & Verified'),
        ('FAILED', 'Failed / Rolled Back'),
    ]

    workspace = models.ForeignKey(NetAutoWorkspace, on_delete=models.CASCADE, related_name='audit_logs')
    device = models.ForeignKey(NetworkDevice, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    executed_by = models.CharField(max_length=100, default="admin")
    action_title = models.CharField(max_length=150, verbose_name="Task Summary (e.g., Provision VLAN 10)")
    protocol_used = models.CharField(max_length=20, choices=PROTOCOL_USED, default='NETMIKO_SSH')
    commands_sent = models.TextField(blank=True, default="")
    output_log = models.TextField(blank=True, default="")
    diff_report = models.TextField(blank=True, default="")
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='SUCCESS')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Automation Audit Log"
        verbose_name_plural = "Automation Audit Logs"

    def __str__(self):
        dev = self.device.hostname if self.device else "System"
        return f"[{self.status}] {self.action_title} on {dev} ({self.created_at.strftime('%H:%M:%S')})"


from django.contrib.auth.hashers import make_password, check_password

class NetAutoStaffUser(models.Model):
    """
    Tenant-isolated IT Staff & Trial User accounts.
    Completely separate from Django's main superuser/admin table.
    """
    tenant = models.ForeignKey(NetAutoTenant, on_delete=models.CASCADE, related_name="staff_users")
    full_name = models.CharField(max_length=120)
    username = models.CharField(max_length=80)
    email = models.EmailField()
    password_hash = models.CharField(max_length=255)
    role_title = models.CharField(max_length=60, default="Network Engineer")
    is_approved = models.BooleanField(default=False, help_text="Check to approve access to this tenant's site")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "username")
        ordering = ["is_approved", "-created_at"]
        verbose_name = "Tenant Staff Approval"
        verbose_name_plural = "Tenant Staff Approvals"

    def set_password(self, raw_password: str):
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password(raw_password, self.password_hash)

    def __str__(self):
        status = "Approved" if self.is_approved else "Pending"
        return f"{self.username} ({self.tenant.tenant_slug}) — {status}"
