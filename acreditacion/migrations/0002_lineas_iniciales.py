from decimal import Decimal

from django.db import migrations

M = Decimal("1000000")

LINEAS = [
    dict(entidad="BYD", nombre="BYD Atto 2 – ICBC tasa fija", tipo="0km", tasa_tipo="fija",
         cuotas="12", tna=Decimal("0"), monto_maximo=20 * M, quebranto=Decimal("7.89"),
         gastos_administrativos=Decimal("400000"), notas="Financia ICBC. Quebranto 7,89% + IVA."),
    dict(entidad="Peugeot / PSA", nombre="Peugeot 208 / 2008 – tasa fija", tipo="0km", tasa_tipo="fija",
         cuotas="12", tna=Decimal("0"), monto_maximo=18 * M, quebranto=Decimal("0"),
         notas="Sin quebranto."),
    dict(entidad="Fiat / FCA", nombre="Fiat Cronos / Pulse / Fastback / Toro", tipo="0km", tasa_tipo="fija",
         cuotas="18", tna=Decimal("0"), monto_maximo=28 * M, quebranto=Decimal("12")),
    dict(entidad="Jeep / RAM", nombre="Jeep Compass Sport", tipo="0km", tasa_tipo="fija",
         cuotas="24", tna=Decimal("0"), monto_maximo=28 * M, quebranto=Decimal("12")),
    dict(entidad="Jeep / RAM", nombre="Jeep Avenger", tipo="0km", tasa_tipo="fija",
         cuotas="24", tna=Decimal("0"), monto_maximo=20 * M, quebranto=Decimal("12")),
    dict(entidad="Jeep / RAM", nombre="RAM", tipo="0km", tasa_tipo="fija",
         cuotas="12", tna=Decimal("0"), monto_maximo=20 * M, quebranto=Decimal("12")),
    dict(entidad="Banco Provincia", nombre="Prendario usados", tipo="usado",
         cotizador_url="https://www.bancoprovincia.com.ar/comercializacionexterna/simulador",
         notas="Completar condiciones."),
    dict(entidad="Banco Nación", nombre="Prendario usados", tipo="usado", cotizador_url="https://masautos.bna.com.ar/Home",
         notas="Nación Más Autos. Completar condiciones."),
    dict(entidad="Lever", nombre="Prendario usados", tipo="usado", cotizador_url="https://www.lever.com.ar",
         notas="Completar condiciones."),
]


def cargar(apps, schema_editor):
    Linea = apps.get_model("acreditacion", "LineaCredito")
    for datos in LINEAS:
        Linea.objects.get_or_create(entidad=datos["entidad"], nombre=datos["nombre"], defaults=datos)


def quitar(apps, schema_editor):
    Linea = apps.get_model("acreditacion", "LineaCredito")
    for datos in LINEAS:
        Linea.objects.filter(entidad=datos["entidad"], nombre=datos["nombre"]).delete()


class Migration(migrations.Migration):
    dependencies = [("acreditacion", "0001_initial")]
    operations = [migrations.RunPython(cargar, quitar)]
