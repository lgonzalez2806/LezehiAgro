"""El rol «Recepcionista» pasa a llamarse «Supervisor» (mismos permisos).

- Cambia las opciones del campo `codigo` de Rol.
- Datos existentes: el rol RECEPCIONISTA se convierte en SUPERVISOR (los usuarios que lo
  tenían siguen asignados a él) y, si existe, el usuario de ejemplo `recepcion_demo` se
  renombra a `supervisor_demo`.
"""
from django.db import migrations, models


def a_supervisor(apps, schema_editor):
    Rol = apps.get_model('cuentas', 'Rol')
    Usuario = apps.get_model('cuentas', 'Usuario')

    rol = Rol.objects.filter(codigo='RECEPCIONISTA').first()
    if rol and not Rol.objects.filter(codigo='SUPERVISOR').exists():
        rol.codigo, rol.nombre = 'SUPERVISOR', 'Supervisor'
        rol.save(update_fields=['codigo', 'nombre'])

    demo = Usuario.objects.filter(username='recepcion_demo').first()
    if demo and not Usuario.objects.filter(username='supervisor_demo').exists():
        demo.username = 'supervisor_demo'
        if demo.email == 'recepcion_demo@ejemplo.local':
            demo.email = 'supervisor_demo@ejemplo.local'
        if (demo.first_name, demo.last_name) == ('Rosa', 'Recepción'):
            demo.first_name, demo.last_name = 'Samuel', 'Supervisor'
        demo.save(update_fields=['username', 'email', 'first_name', 'last_name'])


class Migration(migrations.Migration):

    dependencies = [
        ('cuentas', '0002_roles_iniciales'),
    ]

    operations = [
        migrations.AlterField(
            model_name='rol',
            name='codigo',
            field=models.CharField(
                choices=[('ADMIN', 'Administrador'), ('TECNICO', 'Técnico'), ('SUPERVISOR', 'Supervisor')],
                max_length=20, unique=True, verbose_name='código'),
        ),
        migrations.RunPython(a_supervisor, migrations.RunPython.noop),
    ]
