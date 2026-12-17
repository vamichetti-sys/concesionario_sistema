from pathlib import Path
import os

# ==========================================================
# BASE
# ==========================================================
BASE_DIR = Path(__file__).resolve().parent.parent

# ==========================================================
# ENV (SEGURIDAD: NO ROMPE LOCAL)
# ==========================================================
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# ==========================================================
# SECURITY
# ==========================================================
SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "django-insecure-concesionario-local-dev"  # Solo para desarrollo local
)

# DEBUG se puede activar en local (DEBUG=True), pero en Render SIEMPRE queda
# apagado: Render setea la variable RENDER automáticamente y la usamos como
# candado para que nunca se cuele DEBUG=True en producción (riesgo de seguridad).
DEBUG = (os.getenv("DEBUG", "False") == "True") and (os.getenv("RENDER") is None)

# ==========================================================
# ALLOWED HOSTS (RENDER + LOCAL)
# ==========================================================
ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
]

RENDER_HOST = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)

ALLOWED_HOSTS.append(".onrender.com")

# ==========================================================
# CSRF (RENDER / PRODUCCIÓN)
# ==========================================================
CSRF_TRUSTED_ORIGINS = [
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    # Comodín para cualquier subdominio de Render (evita errores por el nombre
    # exacto; antes había un typo: 'k516' en vez de 'k5i6').
    "https://*.onrender.com",
]
# Si Render expone un hostname propio, también lo confiamos explícitamente.
if RENDER_HOST:
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_HOST}")


# ==========================================================
# APPLICATIONS
# ==========================================================
INSTALLED_APPS = [
    # Django
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",

    # Apps del proyecto
    "community",
    "auditoria",
    "cloudinary_storage",
    "cloudinary",
    "inicio",
    "clientes",
    "vehiculos",
    "ventas.apps.VentasConfig",
    "cuentas",
    "gestoria",
    "calendario",
    "facturacion",
    "reportes.apps.ReportesConfig",
    "asistencia",
    "deudas",
    "boletos",
    "compraventa",
    "documentacion",
    "reventa",
    "presupuestos",
    "cheques",
    "cuentas_internas",
    "crm.apps.CrmConfig",
    "gastos_mensuales",
    "whatsapp_bot",
    "proyectos",
    "contrasenas",
    "gastos_personales",
    "permisos",
    "agenda_pagos",
    "agenda_ingresos",
    "financiacion",
    "marketing",
    "acreditacion",
]

# ==========================================================
# META / MARKETING (Instagram + Facebook)
# Tokens y secretos se cargan como variables de entorno en Render.
# ==========================================================
META_VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN", "")
META_PAGE_ACCESS_TOKEN = os.getenv("META_PAGE_ACCESS_TOKEN", "")
META_APP_SECRET = os.getenv("META_APP_SECRET", "")
# Opcional: forzar la URL base pública del webhook (si no, se deduce del request)
META_WEBHOOK_BASE_URL = os.getenv("META_WEBHOOK_BASE_URL", "")

# ==========================================================
# USUARIO PRINCIPAL (módulo "Proyectos")
# Solo este username puede ver/usar el módulo personal de proyectos.
# Se puede sobreescribir por env var en Render.
# ==========================================================
USUARIO_PRINCIPAL = os.getenv("USUARIO_PRINCIPAL", "Vamichetti")

# ==========================================================
# GESTIÓN INTERNA
# Usuarios con acceso al dashboard de gestión y al módulo de
# Contraseñas (Hamichetti = Hugo y Vamichetti). Configurable por env.
# ==========================================================
USUARIOS_GESTION_INTERNA = [
    u.strip() for u in os.getenv("USUARIOS_GESTION_INTERNA", "Hamichetti,Vamichetti").split(",") if u.strip()
]

# ==========================================================
# MIDDLEWARE
# ==========================================================
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # 🔒 Fuerza login en TODAS las vistas (excepto las que tengan
    # @login_not_required). Reemplaza tener que poner @login_required
    # en cada view del sistema.
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "auditoria.middleware.AuditoriaMiddleware",
    "auditoria.middleware.NoBrowserCacheMiddleware",
    "permisos.middleware.PermisosMiddleware",
]

# ==========================================================
# URLS / WSGI
# ==========================================================
ROOT_URLCONF = "concesionario.urls"
WSGI_APPLICATION = "concesionario.wsgi.application"

# ==========================================================
# DATABASE
# - SQLite en local
# - PostgreSQL en Render (DATABASE_URL)
# ==========================================================
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        "OPTIONS": {
            "timeout": 20,
        },
    }
}

DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    import dj_database_url
    DATABASES["default"] = dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=600,
        ssl_require=True,
    )


# ==========================================================
# PASSWORD VALIDATION
# ==========================================================
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"
    },
]

# ==========================================================
# INTERNATIONALIZATION
# ==========================================================
LANGUAGE_CODE = "es-ar"
TIME_ZONE = "America/Argentina/Buenos_Aires"

USE_I18N = True
USE_TZ = True

# ==========================================================
# STATIC & MEDIA FILES
# ==========================================================
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]

STATICFILES_STORAGE = (
    "whitenoise.storage.CompressedManifestStaticFilesStorage"
)

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Cloudinary (producción)
CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME")
if CLOUDINARY_CLOUD_NAME:
    DEFAULT_FILE_STORAGE = "cloudinary_storage.storage.MediaCloudinaryStorage"
    STORAGES = {
        "default": {
            "BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage",
        },
        "staticfiles": {
            "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
        },
    }
    CLOUDINARY_STORAGE = {
        "CLOUD_NAME": CLOUDINARY_CLOUD_NAME,
        "API_KEY": os.getenv("CLOUDINARY_API_KEY"),
        "API_SECRET": os.getenv("CLOUDINARY_API_SECRET"),
    }

# ==========================================================
# TEMPLATES
# ==========================================================
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "proyectos.context_processors.usuario_principal",
                "permisos.context_processors.secciones_permitidas",
            ],
        },
    },
]

# ==========================================================
# AUTH / LOGIN
# ==========================================================
LOGIN_URL = "ingreso"
LOGIN_REDIRECT_URL = "inicio"
LOGOUT_REDIRECT_URL = "ingreso"

# ==========================================================
# DEFAULT FIELD
# ==========================================================
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ==========================================================
# HTTPS / PROXY (RENDER)
# ==========================================================
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG

CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SAMESITE = "Lax"

# Si el token CSRF falla (típico: token vencido en el login), en vez de la
# pantalla "Prohibido (403)" mostramos un aviso y devolvemos al login.
CSRF_FAILURE_VIEW = "inicio.views.csrf_failure"

# ==========================================================
# SEGURIDAD HTTPS (PRODUCCIÓN)
# ==========================================================
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

X_FRAME_OPTIONS = "DENY"