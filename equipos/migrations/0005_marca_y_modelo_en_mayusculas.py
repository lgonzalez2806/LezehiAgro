"""Datos existentes: marca y modelo de los equipos pasan a MAYÚSCULAS."""
from django.db import migrations


def a_mayusculas(apps, schema_editor):
    Equipo = apps.get_model('equipos', 'Equipo')
    for equipo in Equipo.objects.all():
        marca, modelo = equipo.marca.strip().upper(), equipo.modelo.strip().upper()
        if (marca, modelo) != (equipo.marca, equipo.modelo):
            equipo.marca, equipo.modelo = marca, modelo
            equipo.save(update_fields=['marca', 'modelo'])


class Migration(migrations.Migration):
    dependencies = [('equipos', '0004_normalizar_serie_y_tipo')]
    operations = [migrations.RunPython(a_mayusculas, migrations.RunPython.noop)]
