"""Rutas del módulo Mantenimiento (prefijo /mantenimiento/)."""
from django.urls import path

from . import views

app_name = 'mantenimiento'

urlpatterns = [
    path('planes/', views.PlanLista.as_view(), name='plan_lista'),
    path('planes/nuevo/', views.PlanCrear.as_view(), name='plan_crear'),
    path('planes/<int:pk>/editar/', views.PlanEditar.as_view(), name='plan_editar'),
]
