from django.contrib import admin

from .models import ConsultaCrediticia, LineaCredito


@admin.register(LineaCredito)
class LineaCreditoAdmin(admin.ModelAdmin):
    list_display = ("entidad", "nombre", "tipo", "tasa_tipo", "cuotas", "tna",
                    "quebranto", "monto_maximo", "activa", "vigente_hasta")
    list_filter = ("activa", "tipo", "tasa_tipo", "entidad")
    search_fields = ("entidad", "nombre", "notas")
    list_editable = ("activa",)


@admin.register(ConsultaCrediticia)
class ConsultaCrediticiaAdmin(admin.ModelAdmin):
    list_display = ("fecha", "cuil_enmascarado", "denominacion", "cliente", "semaforo", "usuario")
    list_filter = ("semaforo",)
    search_fields = ("denominacion", "cliente__nombre_completo")
    readonly_fields = ("fecha", "resultado")
