from django.contrib import admin

from .models import (Asignacion, CambioEstado, ConsumoRepuesto, Cotizacion, ManoObra,
                     OrdenTrabajo, OtroCargo, Tarifa)


class AsignacionInline(admin.TabularInline):
    model = Asignacion
    extra = 0


@admin.register(OrdenTrabajo)
class OrdenTrabajoAdmin(admin.ModelAdmin):
    list_display = ('numero', 'equipo', 'estado', 'prioridad', 'tipo_cobertura', 'inicio_programado')
    list_filter = ('estado', 'prioridad', 'tipo_cobertura')
    search_fields = ('numero', 'equipo__codigo_interno', 'equipo__cliente__nombre')
    readonly_fields = ('numero', 'estado', 'creada_por', 'garantia_validada_en',
                       'fecha_finalizacion', 'fecha_entrega')  # el estado solo cambia con las reglas
    inlines = [AsignacionInline]


@admin.register(Tarifa)
class TarifaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'valor_hora', 'activa')


@admin.register(Cotizacion)
class CotizacionAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'estado', 'fecha_emision')
    list_filter = ('estado',)


@admin.register(ConsumoRepuesto)
class ConsumoRepuestoAdmin(admin.ModelAdmin):
    list_display = ('orden', 'repuesto', 'cantidad', 'precio_unitario', 'fecha')

    # Es un registro histórico ligado al kardex: no se edita desde el admin.
    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False


admin.site.register([CambioEstado, ManoObra, OtroCargo])
