"""Módulo Identificación de equipos."""
from django.views.generic import DetailView

from comun.vistas import CrearBase, EditarBase, ListaBase, PermisoMixin

from .forms import EquipoForm
from .models import Equipo


class EquipoLista(ListaBase):
    modulo = 'equipos'
    queryset = Equipo.objects.select_related('cliente')
    titulo = 'Equipos'
    columnas = (
        ('Código', 'codigo_interno'), ('Tipo', 'get_tipo_display'), ('Marca', 'marca'),
        ('Modelo', 'modelo'), ('Año', 'anio'), ('Propietario', 'cliente'),
        ('Estado', 'get_estado_display', 'estado_clase'),
    )
    campos_busqueda = ('codigo_interno', 'numero_serie', 'marca', 'modelo', 'cliente__nombre')
    campo_filtro = 'estado'
    etiqueta_filtro = 'Estado'
    opciones_filtro = Equipo.Estado.choices
    url_detalle = 'equipos:detalle'
    url_nuevo = 'equipos:crear'
    texto_nuevo = 'Nuevo equipo'


class EquipoDetalle(PermisoMixin, DetailView):
    """Ficha del equipo: datos y plan preventivo."""

    modulo = 'equipos'
    queryset = Equipo.objects.select_related('cliente')
    template_name = 'equipos/detalle.html'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        equipo = self.object
        contexto['planes'] = equipo.planes.all()
        contexto['garantias'] = equipo.garantias.all()
        contexto['ordenes'] = equipo.ordenes.all()[:10]
        return contexto


class EquipoCrear(CrearBase):
    modulo = 'equipos'
    model = Equipo
    form_class = EquipoForm
    titulo = 'Nuevo equipo'
    url_cancelar = 'equipos:lista'

    def get_success_message(self, cleaned_data):
        return f'Equipo registrado con el código interno {self.object.codigo_interno}.'

    def get_initial(self):
        # Permite llegar desde la ficha del cliente: /equipos/nuevo/?cliente=<id>
        inicial = super().get_initial()
        if self.request.GET.get('cliente'):
            inicial['cliente'] = self.request.GET['cliente']
        return inicial


class EquipoEditar(EditarBase):
    modulo = 'equipos'
    model = Equipo
    form_class = EquipoForm
    titulo = 'Editar equipo'
    url_cancelar = 'equipos:lista'
    success_message = 'Equipo actualizado.'
