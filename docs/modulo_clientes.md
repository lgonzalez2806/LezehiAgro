# Módulo Clientes y propietarios

App: `clientes/` · Tabla: `clientes` · Prefijo de URL: `/clientes/`

**Objetivo (Word):** registrar clientes y asociar uno o varios equipos a cada propietario, conservando sus datos de contacto.

## Permisos
Ver: todos los roles · Crear/editar: Administrador y Supervisor.

## Pantallas
| URL | Función |
|---|---|
| `/clientes/` | Listado con búsqueda por nombre, documento, teléfono o correo. Botón «Nuevo cliente» |
| `/clientes/nuevo/` | Alta de cliente |
| `/clientes/<id>/` | **Ficha del cliente:** datos de contacto, **equipos del propietario** (con botón «Agregar equipo» ya asociado a él) |
| `/clientes/<id>/editar/` | Edición; aquí se marca como inactivo |

## Datos del cliente
Tipo (persona natural / empresa), nombre o razón social, cédula/RUC (único), teléfono, correo, dirección, persona de contacto, notas, activo.

## Reglas
- El documento (cédula/RUC) no puede repetirse.
- Un cliente con equipos **no se puede borrar** (protegido). Para dejar de usarlo, márcalo como *inactivo*: deja de aparecer al registrar equipos nuevos.

