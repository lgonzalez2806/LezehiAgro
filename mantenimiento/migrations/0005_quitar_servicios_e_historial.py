"""Se eliminan los servicios y el historial de equipos.

Borra las tablas `servicios`, `servicio_repuestos` e `historial_equipo`. Primero debe
quitarse el vínculo del kardex (inventario 0005), por eso la dependencia.
"""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('inventario', '0005_quitar_servicio_del_kardex'),
        ('mantenimiento', '0004_ayuda_plan_que_atiende'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='historialequipo',
            name='equipo',
        ),
        migrations.RemoveField(
            model_name='historialequipo',
            name='servicio',
        ),
        migrations.RemoveField(
            model_name='servicio',
            name='creado_por',
        ),
        migrations.RemoveField(
            model_name='servicio',
            name='equipo',
        ),
        migrations.RemoveField(
            model_name='servicio',
            name='plan',
        ),
        migrations.RemoveField(
            model_name='servicio',
            name='tecnico',
        ),
        migrations.RemoveConstraint(
            model_name='serviciorepuesto',
            name='un_repuesto_por_servicio',
        ),
        migrations.DeleteModel(
            name='HistorialEquipo',
        ),
        migrations.RemoveField(
            model_name='serviciorepuesto',
            name='repuesto',
        ),
        migrations.RemoveField(
            model_name='serviciorepuesto',
            name='servicio',
        ),
        migrations.DeleteModel(
            name='Servicio',
        ),
        migrations.DeleteModel(
            name='ServicioRepuesto',
        ),
    ]
