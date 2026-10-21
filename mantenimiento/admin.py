from django.contrib import admin

from .models import PlanMantenimiento


@admin.register(PlanMantenimiento)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('equipo', 'servicio', 'intervalo_dias', 'ultima_fecha', 'activo')
    list_filter = ('activo',)
