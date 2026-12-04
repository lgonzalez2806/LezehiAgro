from django.contrib import admin

from .models import Equipo


@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):
    list_display = ('codigo_interno', 'tipo', 'marca', 'modelo', 'anio', 'cliente', 'estado')
    search_fields = ('codigo_interno', 'numero_serie', 'marca', 'modelo', 'cliente__nombre')
    list_filter = ('tipo', 'estado')
