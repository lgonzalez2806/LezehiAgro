"""Pantalla de inicio (resumen) y pantalla de alertas operativas."""
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import render

from clientes.models import Cliente
from equipos.models import Equipo
from inventario.models import Repuesto
from mantenimiento.models import PlanMantenimiento
from ordenes.models import OrdenTrabajo

from . import alertas as servicio_alertas


@login_required
def inicio(request):
    # El estado del plan se calcula en Python (depende de la fecha de hoy).
    planes = PlanMantenimiento.objects.filter(activo=True).select_related('equipo__cliente')
    alertas = [p for p in planes if p.estado in (PlanMantenimiento.Estado.VENCIDO, PlanMantenimiento.Estado.PROXIMO)]
    # Primero los vencidos; dentro de cada grupo, por fecha más cercana.
    alertas.sort(key=lambda p: (p.estado != PlanMantenimiento.Estado.VENCIDO, p.proxima_fecha))
    ordenes_abiertas = OrdenTrabajo.objects.filter(estado__in=OrdenTrabajo.ABIERTAS)
    operativas = servicio_alertas.alertas_operativas()
    return render(request, 'panel/inicio.html', {
        'alertas_operativas': operativas[:8],
        'total_alertas': len(operativas),
        'alertas_urgentes': sum(1 for a in operativas if a['nivel'] == 'danger'),
        'total_ordenes': ordenes_abiertas.count(),
        'ordenes_pendientes': ordenes_abiertas.select_related('equipo').order_by('inicio_programado')[:8],
        'total_clientes': Cliente.objects.filter(activo=True).count(),
        'total_equipos': Equipo.objects.exclude(estado=Equipo.Estado.BAJA).count(),
        'planes_por_atender': len(alertas),
        'alertas_plan': alertas[:8],
        'repuestos_bajos': Repuesto.objects.filter(activo=True, existencia__lte=F('stock_minimo'))[:8],
    })


@login_required
def alertas(request):
    """Todas las alertas operativas; ?tipo= filtra por categoría (preventivo, inventario, garantia, orden)."""
    todas = servicio_alertas.alertas_operativas()
    tipo = request.GET.get('tipo', '')
    categorias = servicio_alertas.CATEGORIAS
    cuentas = {clave: sum(1 for a in todas if a['categoria'] == clave) for clave, _ in categorias}
    lista = [a for a in todas if a['categoria'] == tipo] if tipo in cuentas else todas
    return render(request, 'panel/alertas.html', {
        'alertas': lista, 'tipo': tipo if tipo in cuentas else '', 'total': len(todas),
        'categorias': [(clave, texto, cuentas[clave]) for clave, texto in categorias],
    })
