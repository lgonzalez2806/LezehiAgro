"""Cálculo de las métricas del taller para un rango de fechas.

No guarda nada: todo se calcula al momento con los datos de las órdenes. El costo de cada
orden usa los valores que quedaron guardados en sus líneas (no las tarifas de hoy).
"""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Sum
from django.utils import timezone

from ordenes.models import ConsumoRepuesto, Cotizacion, CambioEstado, ManoObra, OrdenTrabajo

CERO = Decimal('0.00')


def rango_por_defecto():
    """Del primer día del mes actual a hoy."""
    hoy = timezone.localdate()
    return hoy.replace(day=1), hoy


def ordenes_creadas(desde, hasta):
    return OrdenTrabajo.objects.filter(fecha_creacion__date__range=(desde, hasta))


def _contar(consulta, campo, opciones):
    """{texto: cantidad} para un campo con opciones; incluye las que tienen 0."""
    cuentas = {fila[campo]: fila['n'] for fila in consulta.values(campo).annotate(n=Count('id'))}
    return [(texto, cuentas.get(valor, 0)) for valor, texto in opciones]


def metricas(desde, hasta):
    creadas = ordenes_creadas(desde, hasta)
    finalizadas = (OrdenTrabajo.objects.filter(fecha_finalizacion__date__range=(desde, hasta))
                   .select_related('equipo')
                   .prefetch_related('consumos', 'mano_obra', 'otros_cargos', 'cotizaciones'))
    entregadas = OrdenTrabajo.objects.filter(fecha_entrega__date__range=(desde, hasta)).count()
    canceladas = CambioEstado.objects.filter(estado_nuevo=OrdenTrabajo.Estado.CANCELADA,
                                             fecha__date__range=(desde, hasta)).count()

    # Tiempo de reparación: desde que ingresa el equipo hasta que se finaliza la orden.
    dias, mano_obra, repuestos, repuestos_costo, otros, total, a_cobrar, garantia = [], CERO, CERO, CERO, CERO, CERO, CERO, CERO
    lista_finalizadas = list(finalizadas)
    for orden in lista_finalizadas:
        dias.append((timezone.localdate(orden.fecha_finalizacion) - orden.fecha_ingreso).days)
        mano_obra += orden.costo_mano_obra
        repuestos += orden.costo_repuestos
        repuestos_costo += orden.costo_repuestos_interno
        otros += orden.total_otros_cargos
        total += orden.total_orden
        a_cobrar += orden.total_a_cobrar
        if orden.es_garantia:
            garantia += orden.total_orden

    importe = ExpressionWrapper(F('horas') * F('tarifa_hora'),
                                output_field=DecimalField(max_digits=14, decimal_places=2))
    por_tecnico = list(
        ManoObra.objects.filter(fecha__date__range=(desde, hasta))
        .values('tecnico__username', 'tecnico__first_name', 'tecnico__last_name')
        .annotate(total_horas=Sum('horas'), total_importe=Sum(importe), ordenes=Count('orden', distinct=True))
        .order_by('-total_horas'))
    for fila in por_tecnico:
        fila['nombre'] = (f"{fila['tecnico__first_name']} {fila['tecnico__last_name']}".strip()
                          or fila['tecnico__username'])

    cotizaciones = Cotizacion.objects.filter(fecha_emision__date__range=(desde, hasta))
    estados = dict(cotizaciones.values_list('estado').annotate(n=Count('id')))
    aprobadas = estados.get(Cotizacion.Estado.APROBADA, 0)
    rechazadas = estados.get(Cotizacion.Estado.RECHAZADA, 0)
    respondidas = aprobadas + rechazadas

    return {
        'desde': desde, 'hasta': hasta,
        'creadas': creadas.count(),
        'finalizadas': len(lista_finalizadas),
        'entregadas': entregadas,
        'canceladas': canceladas,
        'abiertas_hoy': OrdenTrabajo.objects.filter(estado__in=OrdenTrabajo.ABIERTAS).count(),
        'dias_promedio': round(sum(dias) / len(dias), 1) if dias else None,
        'por_estado': _contar(creadas, 'estado', OrdenTrabajo.Estado.choices),
        'por_prioridad': _contar(creadas, 'prioridad', OrdenTrabajo.Prioridad.choices),
        'por_severidad': _contar(creadas, 'severidad', OrdenTrabajo.Severidad.choices),
        'por_cobertura': _contar(creadas, 'tipo_cobertura', OrdenTrabajo.Cobertura.choices),
        'costos': {'mano_obra': mano_obra, 'repuestos': repuestos, 'repuestos_costo': repuestos_costo,
                   'otros': otros, 'total': total, 'a_cobrar': a_cobrar, 'garantia': garantia,
                   'margen_repuestos': repuestos - repuestos_costo},
        'por_tecnico': por_tecnico,
        'top_repuestos': list(
            ConsumoRepuesto.objects.filter(fecha__date__range=(desde, hasta), kardex_devolucion__isnull=True)
            .values('repuesto__codigo', 'repuesto__nombre')
            .annotate(cantidad=Sum('cantidad')).order_by('-cantidad')[:5]),
        'top_equipos': list(
            creadas.values('equipo__codigo_interno', 'equipo__marca', 'equipo__modelo')
            .annotate(n=Count('id')).order_by('-n', 'equipo__codigo_interno')[:5]),
        'cotizaciones': {
            'emitidas': cotizaciones.count(), 'aprobadas': aprobadas, 'rechazadas': rechazadas,
            'pendientes': estados.get(Cotizacion.Estado.PENDIENTE, 0),
            'tasa_aprobacion': round(aprobadas * 100 / respondidas) if respondidas else None,
        },
    }


def _celda(valor):
    """Evita la inyección de fórmulas al abrir el CSV en Excel: un texto que empiece con
    = + - @ se guarda con un apóstrofo delante."""
    texto = '' if valor is None else str(valor)
    return "'" + texto if texto[:1] in ('=', '+', '-', '@') else texto


ENCABEZADO_CSV = ['Orden', 'Equipo', 'Cliente', 'Estado', 'Prioridad', 'Severidad', 'Cobertura',
                  'Ingreso', 'Finalizada', 'Entregada', 'Mano de obra', 'Repuestos', 'Otros cargos',
                  'Total orden', 'A cobrar']


def filas_ordenes(desde, hasta):
    """Una fila por orden creada en el rango, lista para escribir en CSV."""
    ordenes = (ordenes_creadas(desde, hasta).select_related('equipo__cliente')
               .prefetch_related('consumos', 'mano_obra', 'otros_cargos').order_by('numero'))
    for o in ordenes:
        yield [_celda(x) for x in (
            o.numero, o.equipo.codigo_interno, o.equipo.cliente.nombre, o.get_estado_display(),
            o.get_prioridad_display(), o.get_severidad_display() if o.severidad else '',
            o.get_tipo_cobertura_display(), f'{o.fecha_ingreso:%d/%m/%Y}',
            f'{timezone.localtime(o.fecha_finalizacion):%d/%m/%Y}' if o.fecha_finalizacion else '',
            f'{timezone.localtime(o.fecha_entrega):%d/%m/%Y}' if o.fecha_entrega else '',
            o.costo_mano_obra, o.costo_repuestos, o.total_otros_cargos, o.total_orden, o.total_a_cobrar)]
