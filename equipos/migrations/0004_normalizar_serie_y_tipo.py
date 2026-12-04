"""Datos existentes: números de serie en MAYÚSCULAS y tipo «PULVERIZADORA» -> «PULVERIZADOR».

Los tipos antiguos sin equivalente en la lista nueva (cosechadora, sembradora, implemento,
vehículo, otro) NO se tocan: se siguen mostrando tal cual hasta que se edite el equipo.
"""
from django.db import migrations


def normalizar(apps, schema_editor):
    Equipo = apps.get_model('equipos', 'Equipo')
    for equipo in Equipo.objects.all():
        cambios = []
        serie = equipo.numero_serie.strip().upper()
        if serie != equipo.numero_serie:
            # Si en mayúsculas chocara con otra serie existente, se deja como estaba.
            if not Equipo.objects.filter(numero_serie=serie).exclude(pk=equipo.pk).exists():
                equipo.numero_serie = serie
                cambios.append('numero_serie')
        if equipo.tipo == 'PULVERIZADORA':
            equipo.tipo = 'PULVERIZADOR'
            cambios.append('tipo')
        if cambios:
            equipo.save(update_fields=cambios)


class Migration(migrations.Migration):
    dependencies = [('equipos', '0003_alter_equipo_codigo_interno_alter_equipo_tipo')]
    operations = [migrations.RunPython(normalizar, migrations.RunPython.noop)]
