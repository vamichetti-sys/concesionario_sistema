from datetime import date

from django.contrib.auth.models import User
from django.db import models


# ============================================================
# LÍNEA DE CRÉDITO (prendario: bancos, financieras de marca…)
# ============================================================
class LineaCredito(models.Model):

    TIPO = [
        ("0km", "0km"),
        ("usado", "Usado"),
        ("ambos", "0km y usados"),
    ]
    TASA = [
        ("fija", "Fija"),
        ("uva", "UVA"),
    ]

    entidad = models.CharField(max_length=100, help_text="Banco Provincia, ICBC, Fiat/FCA, etc.")
    nombre = models.CharField("Nombre de la línea", max_length=150)
    tipo = models.CharField(max_length=10, choices=TIPO, default="ambos")
    tasa_tipo = models.CharField("Tipo de tasa", max_length=10, choices=TASA, blank=True)

    anio_minimo = models.PositiveIntegerField("Año mínimo del vehículo", null=True, blank=True)
    monto_maximo = models.DecimalField("Monto máximo a financiar", max_digits=14, decimal_places=2, null=True, blank=True)
    cuotas = models.CharField("Cuotas disponibles", max_length=100, blank=True, help_text="Ej: 12, 18, 24")

    tna = models.DecimalField("Tasa / TNA %", max_digits=6, decimal_places=2, null=True, blank=True)
    quebranto = models.DecimalField("Quebranto %", max_digits=6, decimal_places=2, null=True, blank=True)
    gastos_administrativos = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    cotizador_url = models.URLField("Link al cotizador", max_length=500, blank=True)
    notas = models.TextField(blank=True)
    activa = models.BooleanField(default=True)
    vigente_hasta = models.DateField("Vigente hasta", null=True, blank=True)

    actualizada = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["entidad", "nombre"]
        verbose_name = "Línea de crédito"
        verbose_name_plural = "Líneas de crédito"

    def __str__(self):
        return f"{self.entidad} – {self.nombre}"

    @property
    def vencida(self):
        return bool(self.vigente_hasta and self.vigente_hasta < date.today())


# ============================================================
# CONSULTA CREDITICIA (BCRA – Central de Deudores)
# ============================================================
class ConsultaCrediticia(models.Model):

    SEMAFORO = [
        ("verde", "Verde"),
        ("amarillo", "Amarillo"),
        ("rojo", "Rojo"),
    ]

    cliente = models.ForeignKey(
        "clientes.Cliente", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="consultas_crediticias",
    )
    cuil = models.CharField("CUIL", max_length=11)
    denominacion = models.CharField(max_length=200, blank=True, help_text="Nombre que informa el BCRA")
    fecha = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    autorizada = models.BooleanField("El cliente autorizó la consulta", default=False)

    # Datos del vehículo (opcionales) para filtrar las líneas disponibles
    tipo_vehiculo = models.CharField(max_length=10, blank=True, choices=[("0km", "0km"), ("usado", "Usado")])
    anio_vehiculo = models.PositiveIntegerField(null=True, blank=True)

    resultado = models.JSONField(default=dict, blank=True)
    semaforo = models.CharField(max_length=10, choices=SEMAFORO)
    peor_situacion = models.PositiveSmallIntegerField(null=True, blank=True)

    linea_elegida = models.ForeignKey(
        LineaCredito, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="consultas",
    )
    notas = models.TextField(blank=True)

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "Consulta crediticia"
        verbose_name_plural = "Consultas crediticias"

    def __str__(self):
        return f"Consulta {self.cuil_enmascarado} ({self.fecha:%d/%m/%Y})"

    @property
    def cuil_enmascarado(self):
        from .bcra import enmascarar_cuil
        return enmascarar_cuil(self.cuil)
