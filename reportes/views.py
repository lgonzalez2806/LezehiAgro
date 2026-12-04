"""Reportes y métricas del taller. Permiso: módulo `reportes` (Administrador y Supervisor).

Filtro: ?desde=aaaa-mm-dd&hasta=aaaa-mm-dd (por defecto, del 1 del mes a hoy).
"""
import csv

from django.http import HttpResponse
from django.utils.dateparse import parse_date
from django.views import View
from django.views.generic import TemplateView

from comun.vistas import PermisoMixin

from . import pdf, services


def _rango(request):
    por_defecto = services.rango_por_defecto()
    desde = parse_date(request.GET.get('desde', '')) or por_defecto[0]
    hasta = parse_date(request.GET.get('hasta', '')) or por_defecto[1]
    if desde > hasta:
        desde, hasta = hasta, desde
    return desde, hasta


class Resumen(PermisoMixin, TemplateView):
    modulo = 'reportes'
    template_name = 'reportes/resumen.html'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        desde, hasta = _rango(self.request)
        contexto['m'] = services.metricas(desde, hasta)
        return contexto


class OrdenesCsv(PermisoMixin, View):
    """Descarga las órdenes del rango en CSV (se abre directo en Excel)."""

    modulo = 'reportes'

    def get(self, request):
        desde, hasta = _rango(request)
        respuesta = HttpResponse(content_type='text/csv; charset=utf-8')
        respuesta['Content-Disposition'] = f'attachment; filename="ordenes_{desde}_{hasta}.csv"'
        respuesta.write('﻿')  # para que Excel lea bien las tildes
        escritor = csv.writer(respuesta, delimiter=';')
        escritor.writerow(services.ENCABEZADO_CSV)
        escritor.writerows(services.filas_ordenes(desde, hasta))
        return respuesta


class ResumenPdf(PermisoMixin, View):
    """Las mismas métricas de la pantalla, en PDF."""

    modulo = 'reportes'

    def get(self, request):
        desde, hasta = _rango(request)
        return pdf.pdf_resumen(services.metricas(desde, hasta))
