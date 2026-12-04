"""Módulo Clientes y propietarios."""
from django.views.generic import DetailView

from comun.vistas import CrearBase, EditarBase, ListaBase, PermisoMixin

from .forms import ClienteForm
from .models import Cliente


class ClienteLista(ListaBase):
    modulo = 'clientes'
    model = Cliente
    titulo = 'Clientes'
    columnas = (
        ('Nombre', 'nombre'), ('Documento', 'documento'), ('Teléfono', 'telefono'),
        ('Correo', 'correo'), ('Estado', 'activo_texto', 'activo_clase'),
    )
    campos_busqueda = ('nombre', 'documento', 'telefono', 'correo')
    url_detalle = 'clientes:detalle'
    url_nuevo = 'clientes:crear'
    texto_nuevo = 'Nuevo cliente'


class ClienteDetalle(PermisoMixin, DetailView):
    """Datos de contacto y equipos del propietario."""

    modulo = 'clientes'
    model = Cliente
    template_name = 'clientes/detalle.html'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['equipos'] = self.object.equipos.all()
        return contexto


class ClienteCrear(CrearBase):
    modulo = 'clientes'
    model = Cliente
    form_class = ClienteForm
    titulo = 'Nuevo cliente'
    url_cancelar = 'clientes:lista'
    success_message = 'Cliente registrado correctamente.'


class ClienteEditar(EditarBase):
    modulo = 'clientes'
    model = Cliente
    form_class = ClienteForm
    titulo = 'Editar cliente'
    url_cancelar = 'clientes:lista'
    success_message = 'Cliente actualizado.'
