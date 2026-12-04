"""Rutas del panel: pantalla de inicio y alertas operativas."""
from django.urls import path

from . import views

app_name = 'panel'

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('alertas/', views.alertas, name='alertas'),
]
