"""Rutas del módulo Equipos (prefijo /equipos/)."""
from django.urls import path

from . import views

app_name = 'equipos'

urlpatterns = [
    path('', views.EquipoLista.as_view(), name='lista'),
    path('nuevo/', views.EquipoCrear.as_view(), name='crear'),
    path('<int:pk>/', views.EquipoDetalle.as_view(), name='detalle'),
    path('<int:pk>/editar/', views.EquipoEditar.as_view(), name='editar'),
]
