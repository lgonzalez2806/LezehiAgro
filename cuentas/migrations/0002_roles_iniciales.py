"""Crea los roles base al migrar, para poder crear usuarios desde el primer momento."""
from django.db import migrations

ROLES = [
    ('ADMIN', 'Administrador', 'Acceso total, incluida la gestión de usuarios.'),
    ('TECNICO', 'Técnico', 'Registra servicios, planes preventivos y movimientos de inventario.'),
    ('RECEPCIONISTA', 'Recepcionista', 'Registra clientes y equipos; consulta el resto.'),
]


def crear_roles(apps, schema_editor):
    Rol = apps.get_model('cuentas', 'Rol')
    for codigo, nombre, descripcion in ROLES:
        Rol.objects.get_or_create(codigo=codigo, defaults={'nombre': nombre, 'descripcion': descripcion})


class Migration(migrations.Migration):
    dependencies = [('cuentas', '0001_initial')]
    operations = [migrations.RunPython(crear_roles, migrations.RunPython.noop)]
