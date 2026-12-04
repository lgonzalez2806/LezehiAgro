# Módulo Cuentas: login, usuarios y control de acceso

App: `cuentas/` · Tablas: `roles`, `usuarios` · Prefijo de URL: `/cuentas/`

El esquema de acceso usa un **usuario propio con rol**, permisos comprobados **en el servidor** y reflejados en el menú, URLs en español y una carpeta de plantillas por app.
Diferencia deliberada: **no hay registro público** (es un sistema interno); los usuarios los crea el Administrador.

## Cómo se entra
1. Cualquier pantalla exige sesión. Sin sesión → `/cuentas/iniciar-sesion/?next=<pantalla>`.
2. Tras entrar se vuelve a la pantalla pedida o a Inicio.
3. «Salir» (menú de usuario) hace un POST a `/cuentas/cerrar-sesion/` con token CSRF.
4. Las contraseñas se guardan cifradas.

## Roles y permisos

Definidos en **`cuentas/permisos.py`** (única fuente de verdad). `ver` = consultar; `gestionar` = crear/editar/registrar. Las órdenes de trabajo añaden `operar` = registrar el trabajo técnico (diagnóstico, repuestos, horas).

| Módulo | Administrador | Técnico | Supervisor |
|---|---|---|---|
| Clientes | ver + gestionar | ver | ver + gestionar |
| Equipos | ver + gestionar | ver | ver + gestionar |
| Mantenimiento (plan preventivo) | ver + gestionar | ver + gestionar | ver |
| Inventario (repuestos, kardex) | ver + gestionar | ver + gestionar | ver |
| Órdenes de trabajo | ver + gestionar + operar | ver + operar (solo sus órdenes asignadas) | ver + gestionar |
| Garantías | ver + gestionar | ver | ver + gestionar |
| Tarifas de mano de obra | ver + gestionar | — | — |
| Reportes del taller | ver | — | ver |
| Auditoría | ver | — | ver |
| Usuarios | ver + gestionar | — | — |

- Un **superusuario** (creado con `createsuperuser`) recibe automáticamente el rol Administrador.
- Sin permiso → página **403 «Acceso denegado»** (`templates/403.html`). El menú y los botones también se ocultan.
- Un usuario inactivo o con rol inactivo no tiene permisos.

### Cómo se aplica
- **Vistas:** `comun/vistas.py → PermisoMixin` (atributos `modulo` y `accion`).
- **Plantillas:** variable `perm`, p. ej. `{% if perm.clientes.gestionar %}…{% endif %}` (`cuentas/context_processors.py`).
- **Código:** `usuario.puede('inventario', 'gestionar')`.

### Agregar un rol o cambiar permisos
1. En `permisos.py`: agrega el código a `ROLES` y decide en `PERMISOS` a qué módulos accede.
2. `python manage.py makemigrations` (cambia las opciones del campo) y `migrate`.
3. Crea el rol en `/admin/` → *Roles* (o con una migración de datos como `0002_roles_iniciales.py`).

## Pantallas

| URL | Quién | Qué hace |
|---|---|---|
| `/cuentas/iniciar-sesion/` | Todos | Login |
| `/cuentas/perfil/` | Con sesión | Editar nombre, apellido, correo y teléfono propios |
| `/cuentas/perfil/clave/` | Con sesión | Cambiar la contraseña propia |
| `/cuentas/usuarios/` | Administrador | Listado con búsqueda y filtro por rol |
| `/cuentas/usuarios/nuevo/` | Administrador | Crear usuario con su rol y contraseña |
| `/cuentas/usuarios/<id>/editar/` | Administrador | Editar datos, rol y activar/desactivar |
| `/cuentas/usuarios/<id>/clave/` | Administrador | Asignar contraseña nueva |

Para quitar el acceso a alguien, **desactívalo** (no lo borres): se conserva quién registró cada movimiento de inventario.

## Archivos
| Archivo | Función |
|---|---|
| `models.py` | `Rol` y `Usuario` (hereda de `AbstractUser`; `AUTH_USER_MODEL = 'cuentas.Usuario'`) |
| `permisos.py` | Matriz de permisos y función `tiene_permiso()` |
| `context_processors.py` | Expone `perm` a las plantillas |
| `forms.py` | Login, perfil, alta/edición de usuarios, cambio y restablecimiento de contraseña |
| `views.py` / `urls.py` | Pantallas de arriba |
| `admin.py` | Roles y usuarios en `/admin/` |
| `management/commands/seed_demo.py` | Datos de ejemplo (ver README) |
| `migrations/0002_roles_iniciales.py` | Crea los 3 roles al migrar |
| `tests.py` | Login, logout y matriz de permisos por rol |
