"""Actualiza la descripción del rol Técnico (ya no registra servicios)."""
from django.db import migrations


def actualizar(apps, schema_editor):
    Rol = apps.get_model('cuentas', 'Rol')
    Rol.objects.filter(codigo='TECNICO').update(
        descripcion='Registra planes de mantenimiento y movimientos de inventario; consulta clientes y equipos.')


class Migration(migrations.Migration):
    dependencies = [('cuentas', '0003_recepcionista_a_supervisor')]
    operations = [migrations.RunPython(actualizar, migrations.RunPython.noop)]
