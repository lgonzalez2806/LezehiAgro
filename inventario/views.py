"""Módulo Inventario de repuestos y kardex."""
from django.contrib import messages
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import DetailView

from comun.vistas import CrearBase, EditarBase, ListaBase, PermisoMixin

from .forms import MovimientoForm, RepuestoForm
from .models import Kardex, Repuesto
from .services import StockInsuficiente, registrar_movimiento


class RepuestoLista(ListaBase):
    modulo = 'inventario'
    model = Repuesto
    titulo = 'Inventario de repuestos'
    columnas = (
        ('Código', 'codigo'), ('Repuesto', 'nombre'), ('Unidad', 'get_unidad_display'),
        ('Existencia', 'existencia'), ('Stock mínimo', 'stock_minimo'), ('Costo', 'costo'),
        ('Precio de venta', 'precio_venta'), ('Estado', 'stock_texto', 'stock_clase'),
    )
    campos_busqueda = ('codigo', 'nombre', 'descripcion')
    campo_filtro = 'stock'
    etiqueta_filtro = 'Stock'
    opciones_filtro = (('bajo', 'Solo stock bajo'),)
    url_detalle = 'inventario:detalle'
    url_nuevo = 'inventario:crear'
    texto_nuevo = 'Nuevo repuesto'

    def aplicar_filtro(self, queryset, valor):
        if valor == 'bajo':
            return queryset.filter(existencia__lte=F('stock_minimo'))
        return queryset


class RepuestoDetalle(PermisoMixin, DetailView):
    modulo = 'inventario'
    model = Repuesto
    template_name = 'inventario/detalle.html'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['movimientos'] = self.object.movimientos.select_related('usuario')[:30]
        return contexto


class RepuestoCrear(CrearBase):
    modulo = 'inventario'
    model = Repuesto
    form_class = RepuestoForm
    titulo = 'Nuevo repuesto'
    url_cancelar = 'inventario:lista'

    def get_success_message(self, cleaned_data):
        return f'Repuesto registrado con el código interno {self.object.codigo}.'

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        inicial = form.cleaned_data.get('existencia_inicial')
        if inicial:
            registrar_movimiento(self.object, Kardex.Tipo.ENTRADA, inicial,
                                 usuario=self.request.user, motivo='Existencia inicial')
        return respuesta


class RepuestoEditar(EditarBase):
    modulo = 'inventario'
    model = Repuesto
    form_class = RepuestoForm
    titulo = 'Editar repuesto'
    url_cancelar = 'inventario:lista'
    success_message = 'Repuesto actualizado.'


class MovimientoCrear(PermisoMixin, View):
    """Registra una entrada, salida o ajuste de un repuesto."""

    modulo = 'inventario'
    accion = 'gestionar'

    def _render(self, request, repuesto, form):
        return render(request, 'inventario/movimiento.html', {'repuesto': repuesto, 'form': form})

    def get(self, request, pk):
        repuesto = get_object_or_404(Repuesto, pk=pk)
        return self._render(request, repuesto, MovimientoForm())

    def post(self, request, pk):
        repuesto = get_object_or_404(Repuesto, pk=pk)
        form = MovimientoForm(request.POST)
        if form.is_valid():
            datos = form.cleaned_data
            try:
                registrar_movimiento(
                    repuesto, datos['tipo'], datos['cantidad'], usuario=request.user,
                    motivo=datos['motivo'], costo_unitario=datos['costo_unitario'],
                )
            except (StockInsuficiente, ValueError) as error:
                form.add_error(None, str(error))
            else:
                messages.success(request, 'Movimiento registrado en el kardex.')
                return redirect(repuesto)
        return self._render(request, repuesto, form)


class KardexLista(ListaBase):
    modulo = 'inventario'
    queryset = Kardex.objects.select_related('repuesto', 'usuario', 'consumo__orden')
    titulo = 'Kardex (movimientos de inventario)'
    columnas = (
        ('Fecha', 'fecha'), ('Repuesto', 'repuesto'), ('Tipo', 'get_tipo_display', 'tipo_clase'),
        ('Cantidad', 'cantidad'), ('Existencia', 'existencia_posterior'),
        ('Orden', 'consumo.orden'), ('Motivo', 'motivo'), ('Usuario', 'usuario'),
    )
    campos_busqueda = ('repuesto__codigo', 'repuesto__nombre', 'motivo')
    campo_filtro = 'tipo'
    etiqueta_filtro = 'Tipo'
    opciones_filtro = Kardex.Tipo.choices
