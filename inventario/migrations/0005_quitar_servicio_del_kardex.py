"""El kardex ya no se vincula a servicios (los servicios se eliminaron)."""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('inventario', '0004_precio_venta_y_unidad'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='kardex',
            name='servicio',
        ),
    ]
