from pathlib import Path
import os
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

# 🔒 PASTE YOUR SECRET KEY HERE
SECRET_KEY = 'django-insecure-&lz)6!t2ikt-q!3zd*na=dxotv(cu^v#%ua*&(z-za318*^e*l'




DEBUG = True

ALLOWED_HOSTS = [
    '127.0.0.1',
    'localhost',
    '.localhost',
    'ngrok-free.dev',
    '.ngrok-free.dev',
    'corex.ng',
    '.corex.ng',

]

CSRF_TRUSTED_ORIGINS = [
    'https://corex.ng',
    'https://*.corex.ng',
    'https://*.ngrok-free.dev',
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',

    # Cloud Storage & Static Files
    'cloudinary_storage',
    'cloudinary',
    'django.contrib.staticfiles',
    'django.contrib.humanize',

    # Main App Suites
    'menu',
    'modern',
    'advance2',
    'super_admin',
    'modern3',
    'modern4',
    'modern5',
    'modern6',
    'modern7',
    'modern8',
    'modern9',
    'modern10',
    'modern11',
    'modern12',
    'monitor_license',
    'email_sender_app',
    'belmedicare',
    'documentation_hms',
    'farm_project',
    'qr_generator',
    'corex_netauto',
    'deblest_telecom'

]

MIDDLEWARE = [
    # 1. Security & WhiteNoise MUST run BEFORE your custom subdomain router so /static/ is never intercepted
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',

    # 2. Custom Multi-Tenant Subdomain Router
    'super_admin.middleware.MultiTenantSubdomainRouterMiddleware',

    # 3. Standard Django Middleware
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

AUTHENTICATION_BACKENDS = (
    'django.contrib.auth.backends.ModelBackend',
)

ROOT_URLCONF = 'victual_Menu.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'victual_Menu.wsgi.application'

DATABASES = {
    'default': dj_database_url.config(
        default=f"sqlite:///{os.path.join(BASE_DIR, 'db.sqlite3')}",
        conn_max_age=600
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# =========================================================================
# 📨 SMTP EMAIL CONFIGURATION
# =========================================================================
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = 'Corex Multi-Tenant Hub <noreply@corex.ng>'
# =========================================================================
# ☁️ CLOUDINARY & STATIC FILES (DJANGO 6.1 STORAGES)
# =========================================================================



CLOUDINARY_STORAGE = {
    'CLOUD_NAME': 'bggsbtry',
    'API_KEY': '964211934149961',  # 🔑 Replace this with your live API Key
    'API_SECRET': 'vlcCeXeVICjEoMNWMes_j_GKRDM',  # 🔒 Replace this with your live API Secret
}

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

STORAGES = {
    "default": {
        "BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# Required for django-cloudinary-storage compatibility on Django 6.1
STATICFILES_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"


# Ensures WhiteNoise serves files even if collectstatic wasn't re-run locally
WHITENOISE_USE_FINDERS = True

LOGOUT_REDIRECT_URL = '/'
