from django.contrib import admin

from .models import Registro


@admin.register(Registro)
class RegistroAdmin(admin.ModelAdmin):
    """Solo lectura: la bitácora no se puede alterar ni siquiera desde el administrador."""

    list_display = ('fecha', 'usuario_texto', 'accion', 'modelo', 'objeto_texto', 'referencia')
    list_filter = ('accion', 'modelo')
    search_fields = ('usuario_texto', 'objeto_texto', 'referencia')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
