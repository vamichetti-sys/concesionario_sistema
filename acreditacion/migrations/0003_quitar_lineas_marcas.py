from django.db import migrations

# Líneas de marca (0km) cargadas en 0002 que no se usan: quedan solo las que
# tienen cotizador (Banco Provincia, Banco Nación, Lever).
QUITAR = [
    ("BYD", "BYD Atto 2 – ICBC tasa fija"),
    ("Peugeot / PSA", "Peugeot 208 / 2008 – tasa fija"),
    ("Fiat / FCA", "Fiat Cronos / Pulse / Fastback / Toro"),
    ("Jeep / RAM", "Jeep Compass Sport"),
    ("Jeep / RAM", "Jeep Avenger"),
    ("Jeep / RAM", "RAM"),
]


def quitar(apps, schema_editor):
    Linea = apps.get_model("acreditacion", "LineaCredito")
    for entidad, nombre in QUITAR:
        Linea.objects.filter(entidad=entidad, nombre=nombre).delete()


class Migration(migrations.Migration):
    dependencies = [("acreditacion", "0002_lineas_iniciales")]
    operations = [migrations.RunPython(quitar, migrations.RunPython.noop)]
