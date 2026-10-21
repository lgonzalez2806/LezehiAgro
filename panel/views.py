"""Pantalla de inicio: resumen de lo importante (alertas de mantenimiento y stock)."""
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import render

from clientes.models import Cliente
from equipos.models import Equipo
from inventario.models import Repuesto
from mantenimiento.models import PlanMantenimiento


@login_required
def inicio(request):
    # El estado del plan se calcula en Python (depende de la fecha de hoy).
    planes = PlanMantenimiento.objects.filter(activo=True).select_related('equipo__cliente')
    alertas = [p for p in planes if p.estado in (PlanMantenimiento.Estado.VENCIDO, PlanMantenimiento.Estado.PROXIMO)]
    # Primero los vencidos; dentro de cada grupo, por fecha más cercana.
    alertas.sort(key=lambda p: (p.estado != PlanMantenimiento.Estado.VENCIDO, p.proxima_fecha))
    return render(request, 'panel/inicio.html', {
        'total_clientes': Cliente.objects.filter(activo=True).count(),
        'total_equipos': Equipo.objects.exclude(estado=Equipo.Estado.BAJA).count(),
        'planes_por_atender': len(alertas),
        'alertas_plan': alertas[:8],
        'repuestos_bajos': Repuesto.objects.filter(activo=True, existencia__lte=F('stock_minimo'))[:8],
    })
