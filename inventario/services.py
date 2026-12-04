"""Lógica de inventario. Toda variación de existencia pasa por `registrar_movimiento`."""
from decimal import Decimal

from django.db import transaction

from .models import Kardex, Repuesto


class StockInsuficiente(Exception):
    """Se intentó sacar más cantidad de la que hay en existencia."""


@transaction.atomic
def registrar_movimiento(repuesto, tipo, cantidad, usuario=None, motivo='',
                         costo_unitario=None):
    """Registra un movimiento de kardex y actualiza la existencia del repuesto.

    - ENTRADA: suma `cantidad` (> 0). Si se indica `costo_unitario`, actualiza el costo del repuesto.
    - SALIDA : resta `cantidad` (> 0). Falla con StockInsuficiente si no alcanza.
    - AJUSTE : `cantidad` es la existencia REAL contada (>= 0); el sistema calcula la diferencia.
    """
    cantidad = Decimal(cantidad)
    repuesto = Repuesto.objects.select_for_update().get(pk=repuesto.pk)
    anterior = repuesto.existencia

    if tipo == Kardex.Tipo.AJUSTE:
        if cantidad < 0:
            raise ValueError('La existencia contada no puede ser negativa.')
        variacion = cantidad - anterior
    else:
        if cantidad <= 0:
            raise ValueError('La cantidad debe ser mayor que cero.')
        variacion = cantidad if tipo == Kardex.Tipo.ENTRADA else -cantidad

    nueva = anterior + variacion
    if nueva < 0:
        raise StockInsuficiente(
            f'Existencia insuficiente de {repuesto.codigo}: hay {anterior} y se piden {cantidad}.'
        )

    if tipo == Kardex.Tipo.ENTRADA and costo_unitario is not None:
        repuesto.costo = Decimal(costo_unitario)

    movimiento = Kardex.objects.create(
        repuesto=repuesto, tipo=tipo, cantidad=variacion,
        existencia_anterior=anterior, existencia_posterior=nueva,
        costo_unitario=repuesto.costo, motivo=motivo, usuario=usuario,
    )
    repuesto.existencia = nueva
    repuesto.save(update_fields=['existencia', 'costo'])
    return movimiento
