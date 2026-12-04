"""
Rutas principales del proyecto.

Cada app define sus propias rutas y aquí solo se "montan" con include().
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),                      # administración de Django
    path('cuentas/', include('cuentas.urls')),            # login, perfil, usuarios
    path('clientes/', include('clientes.urls')),          # clientes y propietarios
    path('equipos/', include('equipos.urls')),            # identificación de equipos
    path('mantenimiento/', include('mantenimiento.urls')),  # plan de mantenimiento preventivo
    path('inventario/', include('inventario.urls')),      # repuestos y kardex
    path('garantias/', include('garantias.urls')),        # garantías de equipos
    path('ordenes/', include('ordenes.urls')),            # órdenes de trabajo
    path('reportes/', include('reportes.urls')),          # métricas del taller
    path('auditoria/', include('auditoria.urls')),        # bitácora y trazabilidad
    path('', include('panel.urls')),                      # pantalla de inicio
]
