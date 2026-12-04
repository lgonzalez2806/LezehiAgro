from django.contrib import admin

from .models import Garantia


@admin.register(Garantia)
class GarantiaAdmin(admin.ModelAdmin):
    list_display = ('equipo', 'referencia', 'fecha_inicio', 'fecha_fin', 'activa')
    search_fields = ('equipo__codigo_interno', 'referencia')
    list_filter = ('activa',)
