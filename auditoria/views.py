"""Pantallas de la bitácora de auditoría (solo consulta; nadie edita ni borra registros).

Permisos (cuentas/permisos.py, módulo `auditoria`): ver = Administrador y Supervisor.
Filtros: ?q= (texto), ?accion=, ?modulo=, ?ref= (orden/equipo/repuesto), ?desde= y ?hasta= (aaaa-mm-dd).
"""
from django.db.models import Q
from django.utils.dateparse import parse_date
from django.views.generic import DetailView, ListView

from comun.vistas import PermisoMixin

from .models import Registro


class RegistroLista(PermisoMixin, ListView):
    modulo = 'auditoria'
    model = Registro
    template_name = 'auditoria/lista.html'
    paginate_by = 25

    def get_queryset(self):
        consulta = super().get_queryset().select_related('usuario')
        g = self.request.GET
        q = g.get('q', '').strip()
        if q:
            consulta = consulta.filter(Q(objeto_texto__icontains=q) | Q(usuario_texto__icontains=q)
                                       | Q(referencia__icontains=q))
        if g.get('accion') in Registro.Accion.values:
            consulta = consulta.filter(accion=g['accion'])
        if g.get('modulo'):
            consulta = consulta.filter(modelo=g['modulo'])
        if g.get('ref', '').strip():
            consulta = consulta.filter(referencia__iexact=g['ref'].strip())
        desde, hasta = parse_date(g.get('desde', '')), parse_date(g.get('hasta', ''))
        if desde:
            consulta = consulta.filter(fecha__date__gte=desde)
        if hasta:
            consulta = consulta.filter(fecha__date__lte=hasta)
        return consulta

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        parametros = self.request.GET.copy()
        parametros.pop('page', None)
        contexto.update(
            filtros=self.request.GET, parametros=parametros.urlencode(),
            acciones=Registro.Accion.choices,
            modulos=Registro.objects.exclude(modelo='').order_by('modelo')
            .values_list('modelo', flat=True).distinct(),
        )
        return contexto


class RegistroDetalle(PermisoMixin, DetailView):
    modulo = 'auditoria'
    model = Registro
    template_name = 'auditoria/detalle.html'
