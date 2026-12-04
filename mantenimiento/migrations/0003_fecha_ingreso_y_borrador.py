"""Servicio: «fecha del servicio» pasa a «fecha de ingreso» (se renombra, no se pierden datos)
y se agrega el estado Borrador, que pasa a ser el estado inicial."""
import datetime

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('mantenimiento', '0002_quitar_horas_de_motor'),
    ]

    operations = [
        migrations.RenameField(
            model_name='servicio',
            old_name='fecha_servicio',
            new_name='fecha_ingreso',
        ),
        migrations.AlterModelOptions(
            name='servicio',
            options={'ordering': ['-fecha_ingreso', '-id'], 'verbose_name': 'servicio',
                     'verbose_name_plural': 'servicios'},
        ),
        migrations.AlterField(
            model_name='servicio',
            name='fecha_ingreso',
            field=models.DateField(default=datetime.date.today, verbose_name='fecha de ingreso'),
        ),
        migrations.AlterField(
            model_name='servicio',
            name='estado',
            field=models.CharField(
                choices=[('BORRADOR', 'Borrador'), ('PROGRAMADO', 'Programado'),
                         ('EN_PROCESO', 'En proceso'), ('COMPLETADO', 'Completado'),
                         ('CANCELADO', 'Cancelado')],
                default='BORRADOR', max_length=12),
        ),
    ]
