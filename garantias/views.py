"""Módulo Garantías: registro de la cobertura de cada equipo."""
from django.views.generic import DetailView

from comun.vistas import CrearBase, EditarBase, ListaBase, PermisoMixin

from .forms import GarantiaForm
from .models import Garantia


class GarantiaLista(ListaBase):
    modulo = 'garantias'
    queryset = Garantia.objects.select_related('equipo')
    titulo = 'Garantías de equipos'
    columnas = (
        ('Equipo', 'equipo'), ('Referencia', 'referencia'), ('Inicio', 'fecha_inicio'),
        ('Fin', 'fecha_fin'), ('Estado', 'estado_texto', 'estado_clase'),
    )
    campos_busqueda = ('equipo__codigo_interno', 'equipo__marca', 'equipo__cliente__nombre',
                       'referencia')
    campo_filtro = 'estado'
    etiqueta_filtro = 'Estado'
    opciones_filtro = Garantia.Estado.choices
    url_detalle = 'garantias:detalle'
    url_nuevo = 'garantias:crear'
    texto_nuevo = 'Nueva garantía'

    def aplicar_filtro(self, queryset, valor):
        # El estado se calcula con la fecha de hoy, por eso se filtra en Python.
        return queryset.filter(pk__in=[g.pk for g in queryset if g.estado == valor])


class GarantiaDetalle(PermisoMixin, DetailView):
    modulo = 'garantias'
    queryset = Garantia.objects.select_related('equipo__cliente')
    template_name = 'garantias/detalle.html'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['ordenes'] = self.object.ordenes.select_related('equipo')[:20]
        return contexto


class GarantiaCrear(CrearBase):
    modulo = 'garantias'
    model = Garantia
    form_class = GarantiaForm
    titulo = 'Nueva garantía'
    url_cancelar = 'garantias:lista'
    success_message = 'Garantía registrada correctamente.'

    def get_initial(self):
        # Permite llegar desde la ficha del equipo: /garantias/nueva/?equipo=<id>
        inicial = super().get_initial()
        if self.request.GET.get('equipo'):
            inicial['equipo'] = self.request.GET['equipo']
        return inicial


class GarantiaEditar(EditarBase):
    modulo = 'garantias'
    model = Garantia
    form_class = GarantiaForm
    titulo = 'Editar garantía'
    url_cancelar = 'garantias:lista'
    success_message = 'Garantía actualizada.'
