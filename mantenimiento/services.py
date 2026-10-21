"""Lógica de repuestos por servicio, conectada con el kardex del inventario."""
from django.db import transaction

from inventario.models import Kardex
from inventario.services import registrar_movimiento

from .models import ServicioRepuesto


@transaction.atomic
def agregar_repuesto(servicio, repuesto, cantidad, usuario=None):
    """Descuenta `cantidad` del inventario (salida de kardex) y la asocia al servicio.

    Si el repuesto ya estaba en el servicio, suma la cantidad.
    Lanza `inventario.services.StockInsuficiente` si no hay existencia.
    """
    registrar_movimiento(
        repuesto, Kardex.Tipo.SALIDA, cantidad, usuario=usuario,
        motivo=f'Usado en servicio #{servicio.pk}', servicio=servicio,
    )
    linea, creada = ServicioRepuesto.objects.get_or_create(
        servicio=servicio, repuesto=repuesto,
        defaults={'cantidad': cantidad, 'costo_unitario': repuesto.costo},
    )
    if not creada:
        linea.cantidad += cantidad
        linea.save(update_fields=['cantidad'])
    return linea


@transaction.atomic
def quitar_repuesto(linea, usuario=None):
    """Devuelve la cantidad al inventario (entrada de kardex) y borra la línea del servicio."""
    registrar_movimiento(
        linea.repuesto, Kardex.Tipo.ENTRADA, linea.cantidad, usuario=usuario,
        motivo=f'Devuelto desde servicio #{linea.servicio_id}', servicio=linea.servicio,
    )
    linea.delete()
