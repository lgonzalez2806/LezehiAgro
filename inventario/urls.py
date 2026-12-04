"""Rutas del módulo Inventario (prefijo /inventario/)."""
from django.urls import path

from . import views

app_name = 'inventario'

urlpatterns = [
    path('', views.RepuestoLista.as_view(), name='lista'),
    path('nuevo/', views.RepuestoCrear.as_view(), name='crear'),
    path('kardex/', views.KardexLista.as_view(), name='kardex'),
    path('<int:pk>/', views.RepuestoDetalle.as_view(), name='detalle'),
    path('<int:pk>/editar/', views.RepuestoEditar.as_view(), name='editar'),
    path('<int:pk>/movimiento/', views.MovimientoCrear.as_view(), name='movimiento'),
]
