"""Rutas del panel: solo la pantalla de inicio."""
from django.urls import path

from . import views

app_name = 'panel'

urlpatterns = [
    path('', views.inicio, name='inicio'),
]
