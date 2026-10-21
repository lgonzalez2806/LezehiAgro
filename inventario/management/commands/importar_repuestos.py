"""Carga repuestos desde un CSV: python manage.py importar_repuestos [archivo]

Columnas del CSV (con encabezado): descripcion, precioventa, costo.

Reglas:
- Cada fila crea un repuesto con código automático (REP-0001...), nombre = descripcion y
  existencia inicial (por defecto 10) registrada como ENTRADA en el kardex.
- Precio de venta = el MAYOR entre el precio de la lista y (costo + margen %, por defecto 10 %).
  Así nunca se vende por debajo del costo y siempre queda al menos el margen mínimo.
- Es repetible: si ya existe un repuesto con el mismo nombre, se omite (no se duplica
  ni se toca su existencia).
- Los valores se redondean a 2 decimales (el sistema guarda centavos).

Opciones: --existencia, --margen, --unidad, --simular (muestra el resultado sin guardar nada).
"""
import csv
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from inventario.models import Kardex, Repuesto
from inventario.services import registrar_movimiento

CENTAVO = Decimal('0.01')


def redondear(valor):
    return Decimal(valor).quantize(CENTAVO, rounding=ROUND_HALF_UP)


class Command(BaseCommand):
    help = 'Importa repuestos desde un CSV (descripcion, precioventa, costo).'

    def add_arguments(self, parser):
        parser.add_argument('archivo', nargs='?',
                            default=str(settings.BASE_DIR / 'datos' / 'repuestos_iniciales.csv'))
        parser.add_argument('--existencia', type=Decimal, default=Decimal('10'),
                            help='Existencia inicial de cada repuesto (por defecto 10).')
        parser.add_argument('--margen', type=Decimal, default=Decimal('10'),
                            help='Ganancia mínima sobre el costo, en %% (por defecto 10).')
        parser.add_argument('--unidad', default=Repuesto.Unidad.UNIDAD,
                            choices=[valor for valor, _ in Repuesto.Unidad.choices],
                            help='Unidad de medida (por defecto UND = Unidad).')
        parser.add_argument('--simular', action='store_true',
                            help='Muestra qué haría sin guardar nada.')

    @transaction.atomic
    def handle(self, *args, **opciones):
        try:
            with open(opciones['archivo'], encoding='utf-8', newline='') as f:
                filas = list(csv.DictReader(f))
        except OSError as error:
            raise CommandError(f'No se pudo leer el archivo: {error}')

        factor = 1 + opciones['margen'] / Decimal('100')
        creados, omitidos, ajustados, costo_dudoso = 0, 0, [], []

        for numero, fila in enumerate(filas, start=2):  # la fila 1 es el encabezado
            nombre = ' '.join((fila.get('descripcion') or '').split())
            if not nombre:
                raise CommandError(f'Fila {numero}: la descripción está vacía.')
            try:
                costo = redondear(fila['costo'])
                precio_lista = redondear(fila['precioventa'])
            except Exception:
                raise CommandError(f'Fila {numero} ({nombre}): costo o precio no son números válidos.')

            if Repuesto.objects.filter(nombre__iexact=nombre).exists():
                omitidos += 1
                continue

            precio = max(precio_lista, redondear(costo * factor))
            if precio != precio_lista:
                ajustados.append((nombre, precio_lista, precio, costo))
            if costo <= CENTAVO:
                costo_dudoso.append((nombre, costo, precio))

            repuesto = Repuesto.objects.create(
                nombre=nombre, unidad=opciones['unidad'], costo=costo, precio_venta=precio)
            if opciones['existencia'] > 0:
                registrar_movimiento(repuesto, Kardex.Tipo.ENTRADA, opciones['existencia'],
                                     motivo='Carga inicial de inventario')
            creados += 1

        verbo = 'Se crearían' if opciones['simular'] else 'Creados'
        self.stdout.write(self.style.SUCCESS(
            f'{verbo}: {creados} repuestos con existencia {opciones["existencia"]} · '
            f'omitidos (ya existían): {omitidos}'))
        self.stdout.write(f'Precio ajustado a costo + {opciones["margen"]}%: {len(ajustados)} repuestos')
        for nombre, antes, despues, costo in ajustados:
            self.stdout.write(f'   {nombre[:55]:<55} costo {costo:>7}  lista {antes:>7} -> {despues:>7}')
        if costo_dudoso:
            self.stdout.write(self.style.WARNING(
                f'Revisar: {len(costo_dudoso)} repuestos con costo de 0.01 (¿falta el costo real?):'))
            for nombre, costo, precio in costo_dudoso:
                self.stdout.write(f'   {nombre[:55]:<55} costo {costo:>7}  precio {precio:>7}')

        if opciones['simular']:
            transaction.set_rollback(True)
            self.stdout.write(self.style.NOTICE('Simulación: no se guardó nada.'))
