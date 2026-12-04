"""Alertas operativas: lo que hay que atender hoy, reunido de todos los módulos.

Cada alerta es un diccionario: categoria, nivel (danger/warning/info), titulo, detalle, url.
Para cambiar cuándo salta una alerta, edita las constantes de abajo.
"""
from datetime import timedelta

from django.db.models import F
from django.urls import reverse
from django.utils import timezone

from garantias.models import Garantia
from inventario.models import Repuesto
from mantenimiento.models import PlanMantenimiento
from ordenes.models import Cotizacion, OrdenTrabajo

DIAS_AVISO_GARANTIA = 30     # garantías que vencen en este plazo
DIAS_SIN_ENTREGAR = 3        # orden finalizada que lleva tantos días sin entregarse

CATEGORIAS = (
    ('preventivo', 'Mantenimiento preventivo'),
    ('inventario', 'Inventario'),
    ('garantia', 'Garantías'),
    ('orden', 'Órdenes de trabajo'),
)
ORDEN_NIVEL = {'danger': 0, 'warning': 1, 'info': 2}


def _alerta(categoria, nivel, titulo, detalle, url):
    return {'categoria': categoria, 'nivel': nivel, 'titulo': titulo, 'detalle': detalle, 'url': url}


def alertas_operativas():
    ahora = timezone.now()
    hoy = timezone.localdate()
    alertas = []

    # Preventivos vencidos o próximos a vencer
    planes = PlanMantenimiento.objects.filter(activo=True).select_related('equipo')
    for plan in planes:
        if plan.estado == PlanMantenimiento.Estado.VENCIDO:
            alertas.append(_alerta('preventivo', 'danger', f'{plan.equipo.codigo_interno} · {plan.servicio}',
                                   f'Mantenimiento vencido desde el {plan.proximo_texto}',
                                   reverse('equipos:detalle', args=[plan.equipo_id])))
        elif plan.estado == PlanMantenimiento.Estado.PROXIMO:
            alertas.append(_alerta('preventivo', 'warning', f'{plan.equipo.codigo_interno} · {plan.servicio}',
                                   f'Toca el {plan.proximo_texto} (en {plan.dias_restantes} día(s))',
                                   reverse('equipos:detalle', args=[plan.equipo_id])))

    # Repuestos agotados o con stock bajo
    for r in Repuesto.objects.filter(activo=True, existencia__lte=F('stock_minimo')):
        agotado = r.existencia <= 0
        alertas.append(_alerta('inventario', 'danger' if agotado else 'warning', f'{r.codigo} · {r.nombre}',
                               ('Agotado' if agotado else 'Stock bajo') + f': {r.existencia} (mínimo {r.stock_minimo})',
                               r.get_absolute_url()))

    # Garantías por vencer
    limite = hoy + timedelta(days=DIAS_AVISO_GARANTIA)
    for g in Garantia.objects.filter(activa=True, fecha_inicio__lte=hoy, fecha_fin__gte=hoy,
                                     fecha_fin__lte=limite).select_related('equipo'):
        dias = (g.fecha_fin - hoy).days
        alertas.append(_alerta('garantia', 'warning' if dias > 7 else 'danger',
                               f'Garantía de {g.equipo.codigo_interno}',
                               f'Vence el {g.fecha_fin:%d/%m/%Y} (en {dias} día(s))', g.get_absolute_url()))

    # Órdenes atrasadas, urgentes sin técnico, finalizadas sin entregar y cotizaciones vencidas
    for o in OrdenTrabajo.objects.filter(estado__in=OrdenTrabajo.ABIERTAS).select_related('equipo'):
        if o.fin_programado < ahora:
            alertas.append(_alerta('orden', 'danger', f'{o.numero} · {o.equipo.codigo_interno}',
                                   f'Atrasada: debía terminar el {timezone.localtime(o.fin_programado):%d/%m/%Y %H:%M}',
                                   o.get_absolute_url()))
        elif o.estado == OrdenTrabajo.Estado.BORRADOR and o.prioridad in (
                OrdenTrabajo.Prioridad.ALTA, OrdenTrabajo.Prioridad.URGENTE):
            alertas.append(_alerta('orden', 'warning', f'{o.numero} · {o.equipo.codigo_interno}',
                                   f'Prioridad {o.get_prioridad_display().lower()} y aún sin asignar técnico',
                                   o.get_absolute_url()))
    espera = ahora - timedelta(days=DIAS_SIN_ENTREGAR)
    for o in OrdenTrabajo.objects.filter(estado=OrdenTrabajo.Estado.FINALIZADA,
                                         fecha_finalizacion__lte=espera).select_related('equipo'):
        alertas.append(_alerta('orden', 'info', f'{o.numero} · {o.equipo.codigo_interno}',
                               f'Finalizada el {timezone.localtime(o.fecha_finalizacion):%d/%m/%Y} y sin entregar',
                               o.get_absolute_url()))
    for c in Cotizacion.objects.filter(estado=Cotizacion.Estado.PENDIENTE).select_related('orden__equipo'):
        if c.vencida:
            alertas.append(_alerta('orden', 'warning', f'{c.numero_texto} · {c.orden.numero}',
                                   f'Cotización vencida el {c.valida_hasta:%d/%m/%Y} sin respuesta del cliente',
                                   c.orden.get_absolute_url()))

    alertas.sort(key=lambda a: (ORDEN_NIVEL[a['nivel']], a['categoria'], a['titulo']))
    return alertas
