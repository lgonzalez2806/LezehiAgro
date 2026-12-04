"""Control de acceso por rol.

Este archivo es la ÚNICA fuente de verdad de "quién puede qué".
- `ver`       : entrar a las pantallas de consulta del módulo.
- `gestionar` : crear, editar y registrar movimientos en el módulo.
- `operar`    : (solo órdenes de trabajo) registrar el trabajo técnico: diagnóstico, repuestos, horas.

El control se aplica en el servidor (`comun.vistas.PermisoMixin`) y se refleja en el menú
y en los botones de las plantillas con la variable `perm` (ver context_processors.py).
Para crear un rol nuevo: agrega su código aquí, créalo en /admin/ (tabla roles) y
decide en `PERMISOS` a qué módulos accede.
"""

ADMIN = 'ADMIN'
TECNICO = 'TECNICO'
SUPERVISOR = 'SUPERVISOR'

# (código, nombre) -> se usan como opciones del campo Rol.codigo
ROLES = [
    (ADMIN, 'Administrador'),
    (TECNICO, 'Técnico'),
    (SUPERVISOR, 'Supervisor'),
]

TODOS = (ADMIN, TECNICO, SUPERVISOR)

PERMISOS = {
    'clientes':      {'ver': TODOS, 'gestionar': (ADMIN, SUPERVISOR)},
    'equipos':       {'ver': TODOS, 'gestionar': (ADMIN, SUPERVISOR)},
    'mantenimiento': {'ver': TODOS, 'gestionar': (ADMIN, TECNICO)},
    'inventario':    {'ver': TODOS, 'gestionar': (ADMIN, TECNICO)},
    'ordenes':       {'ver': TODOS, 'gestionar': (ADMIN, SUPERVISOR), 'operar': (ADMIN, TECNICO)},
    'garantias':     {'ver': TODOS, 'gestionar': (ADMIN, SUPERVISOR)},
    'tarifas':       {'ver': (ADMIN,), 'gestionar': (ADMIN,)},
    'reportes':      {'ver': (ADMIN, SUPERVISOR)},
    'auditoria':     {'ver': (ADMIN, SUPERVISOR)},
    'usuarios':      {'ver': (ADMIN,), 'gestionar': (ADMIN,)},
}


def tiene_permiso(usuario, modulo, accion='ver'):
    """True si el usuario puede realizar `accion` en `modulo`."""
    if not usuario.is_authenticated or not usuario.is_active:
        return False
    if usuario.is_superuser:
        return True
    rol = getattr(usuario, 'rol', None)
    if rol is None or not rol.activo:
        return False
    return rol.codigo in PERMISOS.get(modulo, {}).get(accion, ())
