from django.contrib import admin

from .models import Kardex, Repuesto


@admin.register(Repuesto)
class RepuestoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'existencia', 'stock_minimo', 'costo', 'precio_venta', 'activo')
    search_fields = ('codigo', 'nombre')
    readonly_fields = ('existencia',)  # la existencia solo cambia con kardex


@admin.register(Kardex)
class KardexAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'repuesto', 'tipo', 'cantidad', 'existencia_posterior', 'usuario')
    list_filter = ('tipo',)
    # El kardex es un registro histórico: no se edita desde el admin.
    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False
