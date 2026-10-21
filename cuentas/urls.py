"""Rutas de cuentas (prefijo /cuentas/)."""
from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm

app_name = 'cuentas'

urlpatterns = [
    path(
        'iniciar-sesion/',
        auth_views.LoginView.as_view(
            template_name='registration/login.html',
            authentication_form=LoginForm,
            redirect_authenticated_user=True,  # si ya inició sesión, va al panel
        ),
        name='login',
    ),
    # Logout solo por POST (seguro frente a CSRF); el botón del menú es un <form>.
    path('cerrar-sesion/', auth_views.LogoutView.as_view(), name='logout'),
    path('perfil/', views.perfil, name='perfil'),
    path('perfil/clave/', views.CambiarClaveView.as_view(), name='cambiar_clave'),
    # Administración de usuarios (solo Administrador)
    path('usuarios/', views.UsuarioLista.as_view(), name='usuario_lista'),
    path('usuarios/nuevo/', views.UsuarioCrear.as_view(), name='usuario_crear'),
    path('usuarios/<int:pk>/editar/', views.UsuarioEditar.as_view(), name='usuario_editar'),
    path('usuarios/<int:pk>/clave/', views.usuario_restablecer_clave, name='usuario_clave'),
]
