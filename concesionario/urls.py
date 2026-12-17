from django.contrib import admin
from django.urls import path, include
from inicio import views as inicio_views
from crm import views as crm_views
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # ===============================
    # 🛠 ADMIN
    # ===============================
    path('admin/', admin.site.urls),

    # ===============================
    # 🔐 LOGIN PRINCIPAL
    # ===============================
    path('login/', inicio_views.ingreso, name='ingreso'),
    path('', inicio_views.ingreso),

    # ===============================
    # 📨 FORMULARIO DE CONTACTO PÚBLICO
    # ===============================
    path('contacto/', crm_views.contacto_publico, name='contacto_publico'),

    # ===============================
    # 🏠 DASHBOARD PRINCIPAL
    # ===============================
    path('inicio/', inicio_views.inicio, name='inicio'),

    # PDF: documentación para la entrega de un vehículo
    path('doc-entrega/pdf/', inicio_views.doc_entrega_pdf, name='doc_entrega_pdf'),

    # PDF: resumen general (ventas, vendidos con deuda, cuentas con deuda)
    path('resumen-general/pdf/', inicio_views.resumen_general_pdf, name='resumen_general_pdf'),

    # ===============================
    # 🚪 CERRAR SESIÓN
    # ===============================
    path('logout/', inicio_views.cerrar_sesion, name='logout'),

    # ===============================
    # RECORDATORIOS
    # ===============================
    path('recordatorio/agregar/', inicio_views.agregar_recordatorio, name='agregar_recordatorio'),
    path('recordatorio/<int:pk>/completar/', inicio_views.completar_recordatorio, name='completar_recordatorio'),
    path('recordatorio/<int:pk>/eliminar/', inicio_views.eliminar_recordatorio, name='eliminar_recordatorio'),

    # ===============================
    # BANCOS (cuentas bancarias propias)
    # ===============================
    path('bancos/', inicio_views.bancos, name='bancos'),
    path('bancos/pdf/', inicio_views.bancos_pdf, name='bancos_pdf'),
    path('bancos/<int:pk>/editar/', inicio_views.editar_banco, name='editar_banco'),
    path('bancos/<int:pk>/eliminar/', inicio_views.eliminar_banco, name='eliminar_banco'),

    # ===============================
    # 🔁 RECUPERAR CONTRASEÑA
    # ===============================
    path(
        'recuperar/',
        auth_views.PasswordResetView.as_view(
            template_name='inicio/recuperar.html'
        ),
        name='password_reset'
    ),
    path(
        'recuperar/enviado/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='inicio/recuperar_enviado.html'
        ),
        name='password_reset_done'
    ),
    path(
        'recuperar/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='inicio/restablecer.html'
        ),
        name='password_reset_confirm'
    ),
    path(
        'recuperar/completo/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='inicio/restablecer_completo.html'
        ),
        name='password_reset_complete'
    ),

    # ===============================
    # 📦 APPS INTERNAS
    # ===============================
    path('vehiculos/', include('vehiculos.urls')),
    path(
        'clientes/',
        include(('clientes.urls', 'clientes'), namespace='clientes')
    ),
    path('cuentas/', include('cuentas.urls')),
    path('calendario/', include('calendario.urls')),

    # ===============================
    # ⭐ NUEVAS ÁREAS DEL SISTEMA
    # ===============================
    path('compraventa/', include('compraventa.urls')),
    path('ventas/', include('ventas.urls')),
    path('gestoria/', include('gestoria.urls')),
    path('facturacion/', include('facturacion.urls')),
    path('reportes/', include('reportes.urls')),
    path('asistencia/', include('asistencia.urls')),
    path('documentacion/', include('documentacion.urls')),

    # ===============================
    # 📄 BOLETOS DE COMPRAVENTA
    # ===============================
    path('boletos/', include('boletos.urls')),

    # ===============================
    # 💸 DEUDAS
    # ===============================
    path('deudas/', include('deudas.urls')),

    # ===============================
    # 📋 PRESUPUESTOS
    # ===============================
    path('presupuestos/', include('presupuestos.urls')),

    # ===============================
    # 🔒 GESTIÓN INTERNA (NUEVO)
    # ===============================
    path('cheques/', include('cheques.urls')),
    path('cuentas-internas/', include('cuentas_internas.urls')),
    path('reventa/', include('reventa.urls')),
    path('crm/', include('crm.urls')),
    path('gastos-mensuales/', include('gastos_mensuales.urls')),
    path('contrasenas/', include('contrasenas.urls')),
    path('gastos-personales/', include('gastos_personales.urls')),
    path('permisos/', include('permisos.urls')),
    path('agenda-pagos/', include('agenda_pagos.urls')),
    path('agenda-ingresos/', include('agenda_ingresos.urls')),
    path('financiacion/', include('financiacion.urls')),
    path('acreditacion/', include('acreditacion.urls')),
    path('community/', include('community.urls')),
    path('auditoria/', include('auditoria.urls')),

    # ===============================
    # BOT WHATSAPP (TWILIO)
    # ===============================
    path('whatsapp/', include('whatsapp_bot.urls')),

    # ===============================
    # 📌 PROYECTOS (módulo personal)
    # ===============================
    path('proyectos/', include('proyectos.urls', namespace='proyectos')),

    # ===============================
    # 📣 MARKETING (Meta: Instagram + Facebook)
    # ===============================
    path('marketing/', include('marketing.urls')),
]

# ==========================================================
# 📂 MEDIA FILES (SOLO EN DESARROLLO)
# ==========================================================
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )