"""Vistas base reutilizables: listado con búsqueda/paginación y formularios de alta/edición.

Cada módulo hereda de estas clases y solo declara qué muestra (columnas, búsqueda, rutas).
El control de acceso se hace aquí, en el servidor, con `PermisoMixin`.
"""
from django.contrib.auth.mixins import AccessMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.urls import reverse
from django.views.generic import CreateView, ListView, UpdateView

from cuentas.permisos import tiene_permiso


class PermisoMixin(AccessMixin):
    """Exige sesión iniciada y permiso sobre un módulo.

    - Sin sesión            -> redirige al login.
    - Con sesión sin permiso -> error 403 (templates/403.html).
    """

    modulo = None          # clave de cuentas/permisos.py (p. ej. 'clientes')
    accion = 'ver'         # 'ver' o 'gestionar'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or not tiene_permiso(request.user, self.modulo, self.accion):
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)


def _valor(objeto, ruta):
    """Lee `a.b.c` de un objeto; si es método lo ejecuta. Vacío -> '—'."""
    for parte in ruta.split('.'):
        objeto = getattr(objeto, parte, None)
        if callable(objeto):
            objeto = objeto()
        if objeto is None:
            break
    return '—' if objeto in (None, '') else objeto


class ListaBase(PermisoMixin, ListView):
    """Listado genérico con búsqueda (?q=), filtro opcional (?f=) y paginación."""

    template_name = 'comun/lista.html'
    paginate_by = 15
    titulo = ''
    columnas = ()           # ((titulo, 'atributo'[, 'atributo_con_clase_badge']), ...)
    campos_busqueda = ()    # campos del modelo donde busca ?q= (icontains)
    campo_filtro = None     # campo del modelo filtrado por ?f=
    etiqueta_filtro = ''
    opciones_filtro = ()    # ((valor, texto), ...)
    url_detalle = None      # nombre de URL; la primera columna enlaza al detalle
    url_nuevo = None        # nombre de URL del botón "Nuevo"
    texto_nuevo = 'Nuevo'

    def aplicar_filtro(self, queryset, valor):
        """Filtro por defecto; sobrescribir si el filtro es especial."""
        return queryset.filter(**{self.campo_filtro: valor})

    def get_queryset(self):
        queryset = super().get_queryset()
        q = self.request.GET.get('q', '').strip()
        if q and self.campos_busqueda:
            condicion = Q()
            for campo in self.campos_busqueda:
                condicion |= Q(**{f'{campo}__icontains': q})
            queryset = queryset.filter(condicion)
        valor = self.request.GET.get('f', '')
        if valor and self.campo_filtro:
            queryset = self.aplicar_filtro(queryset, valor)
        return queryset

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        filas = []
        for objeto in contexto['page_obj']:
            celdas = []
            for columna in self.columnas:
                celda = {'texto': _valor(objeto, columna[1]), 'clase': ''}
                if len(columna) > 2:
                    celda['clase'] = _valor(objeto, columna[2])
                celdas.append(celda)
            url = reverse(self.url_detalle, args=[objeto.pk]) if self.url_detalle else None
            filas.append({'url': url, 'celdas': celdas})
        parametros = self.request.GET.copy()
        parametros.pop('page', None)
        contexto.update(
            titulo=self.titulo,
            columnas=self.columnas,
            filas=filas,
            q=self.request.GET.get('q', ''),
            f=self.request.GET.get('f', ''),
            etiqueta_filtro=self.etiqueta_filtro,
            opciones_filtro=self.opciones_filtro,
            url_nuevo=reverse(self.url_nuevo) if self.url_nuevo else None,
            texto_nuevo=self.texto_nuevo,
            puede_gestionar=tiene_permiso(self.request.user, self.modulo, 'gestionar'),
            parametros=parametros.urlencode(),
        )
        return contexto


class _FormularioMixin(PermisoMixin, SuccessMessageMixin):
    accion = 'gestionar'
    template_name = 'comun/formulario.html'
    titulo = ''
    url_cancelar = None     # nombre de URL del botón "Cancelar"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['titulo'] = self.titulo
        contexto['url_cancelar'] = reverse(self.url_cancelar) if self.url_cancelar else '#'
        return contexto


class CrearBase(_FormularioMixin, CreateView):
    """Alta genérica. Tras guardar va a `modelo.get_absolute_url()`."""


class EditarBase(_FormularioMixin, UpdateView):
    """Edición genérica. Tras guardar va a `modelo.get_absolute_url()`."""
