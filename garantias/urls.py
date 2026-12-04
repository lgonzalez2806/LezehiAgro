"""Rutas del módulo Garantías (prefijo /garantias/)."""
from django.urls import path

from . import views

app_name = 'garantias'

urlpatterns = [
    path('', views.GarantiaLista.as_view(), name='lista'),
    path('nueva/', views.GarantiaCrear.as_view(), name='crear'),
    path('<int:pk>/', views.GarantiaDetalle.as_view(), name='detalle'),
    path('<int:pk>/editar/', views.GarantiaEditar.as_view(), name='editar'),
]
