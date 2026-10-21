"""Vistas de cuentas: perfil propio y administración de usuarios (solo Administrador)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_http_methods

from comun.vistas import CrearBase, EditarBase, ListaBase

from .forms import (
    CambiarClaveForm, PerfilForm, RestablecerClaveForm, UsuarioCrearForm, UsuarioEditarForm,
)
from .models import Usuario
from .permisos import ROLES, tiene_permiso


@login_required
def perfil(request):
    """El usuario ve y edita sus propios datos."""
    form = PerfilForm(request.POST or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Perfil actualizado correctamente.')
        return redirect('cuentas:perfil')
    return render(request, 'cuentas/perfil.html', {'form': form})


class CambiarClaveView(PasswordChangeView):
    """Cambio de contraseña propio (exige la contraseña actual)."""

    form_class = CambiarClaveForm
    template_name = 'comun/formulario.html'
    success_url = reverse_lazy('cuentas:perfil')

    def form_valid(self, form):
        messages.success(self.request, 'Contraseña actualizada.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto.update(titulo='Cambiar contraseña', url_cancelar=reverse_lazy('cuentas:perfil'))
        return contexto


# ---- Administración de usuarios (módulo "usuarios": solo Administrador) ----

class UsuarioLista(ListaBase):
    modulo = 'usuarios'
    queryset = Usuario.objects.select_related('rol')
    titulo = 'Usuarios'
    columnas = (
        ('Usuario', 'username'), ('Nombre', 'nombre_completo'), ('Correo', 'email'),
        ('Rol', 'rol'), ('Activo', 'activo_texto', 'activo_clase'),
    )
    campos_busqueda = ('username', 'first_name', 'last_name', 'email')
    campo_filtro = 'rol__codigo'
    etiqueta_filtro = 'Rol'
    url_detalle = 'cuentas:usuario_editar'
    url_nuevo = 'cuentas:usuario_crear'
    texto_nuevo = 'Nuevo usuario'

    opciones_filtro = ROLES


class UsuarioCrear(CrearBase):
    modulo = 'usuarios'
    model = Usuario
    form_class = UsuarioCrearForm
    titulo = 'Nuevo usuario'
    url_cancelar = 'cuentas:usuario_lista'
    success_message = 'Usuario creado correctamente.'
    success_url = reverse_lazy('cuentas:usuario_lista')


class UsuarioEditar(EditarBase):
    modulo = 'usuarios'
    model = Usuario
    form_class = UsuarioEditarForm
    titulo = 'Editar usuario'
    url_cancelar = 'cuentas:usuario_lista'
    success_message = 'Usuario actualizado.'
    success_url = reverse_lazy('cuentas:usuario_lista')
    template_name = 'cuentas/usuario_editar.html'


@login_required
@require_http_methods(['GET', 'POST'])
def usuario_restablecer_clave(request, pk):
    """El administrador asigna una contraseña nueva a otro usuario."""
    if not tiene_permiso(request.user, 'usuarios', 'gestionar'):
        raise PermissionDenied
    usuario = get_object_or_404(Usuario, pk=pk)
    form = RestablecerClaveForm(usuario, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Contraseña de {usuario.username} actualizada.')
        return redirect('cuentas:usuario_lista')
    return render(request, 'comun/formulario.html', {
        'form': form,
        'titulo': f'Nueva contraseña para {usuario.username}',
        'url_cancelar': reverse_lazy('cuentas:usuario_lista'),
    })
