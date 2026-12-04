"""Expone `perm` a todas las plantillas: {% if perm.clientes.gestionar %} ... {% endif %}."""
from .permisos import PERMISOS, tiene_permiso


def permisos(request):
    usuario = request.user
    return {
        'perm': {
            modulo: {accion: tiene_permiso(usuario, modulo, accion) for accion in acciones}
            for modulo, acciones in PERMISOS.items()
        }
    }
