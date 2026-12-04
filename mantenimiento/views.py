"""Módulo Mantenimiento: plan de mantenimiento preventivo."""
from comun.vistas import CrearBase, EditarBase, ListaBase

from .forms import PlanForm
from .models import PlanMantenimiento


class PlanLista(ListaBase):
    modulo = 'mantenimiento'
    queryset = PlanMantenimiento.objects.select_related('equipo')
    template_name = 'mantenimiento/plan_lista.html'
    titulo = 'Plan de mantenimiento preventivo'
    columnas = (
        ('Equipo', 'equipo'), ('Plan', 'servicio'), ('Se repite cada (días)', 'intervalo_dias'),
        ('Último', 'ultima_fecha'), ('Próximo', 'proximo_texto'),
        ('Estado', 'estado_texto', 'estado_clase'),
    )
    campos_busqueda = ('equipo__codigo_interno', 'equipo__marca', 'servicio')
    url_nuevo = 'mantenimiento:plan_crear'
    texto_nuevo = 'Nuevo plan'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        # Cada fila lleva su plan para mostrar el botón de edición.
        for fila, plan in zip(contexto['filas'], contexto['page_obj']):
            fila['plan'] = plan
        return contexto


class PlanCrear(CrearBase):
    modulo = 'mantenimiento'
    model = PlanMantenimiento
    form_class = PlanForm
    titulo = 'Nuevo plan de mantenimiento'
    url_cancelar = 'mantenimiento:plan_lista'
    success_message = 'Plan registrado correctamente.'

    def get_initial(self):
        # Permite llegar desde la ficha del equipo: /mantenimiento/planes/nuevo/?equipo=<id>
        inicial = super().get_initial()
        if self.request.GET.get('equipo'):
            inicial['equipo'] = self.request.GET['equipo']
        return inicial


class PlanEditar(EditarBase):
    modulo = 'mantenimiento'
    model = PlanMantenimiento
    form_class = PlanForm
    titulo = 'Editar plan de mantenimiento'
    url_cancelar = 'mantenimiento:plan_lista'
    success_message = 'Plan actualizado.'
