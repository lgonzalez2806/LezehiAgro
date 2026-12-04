# Módulo Identificación de equipos

App: `equipos/` · Tabla: `equipos` · Prefijo de URL: `/equipos/`

**Objetivo:** cada equipo maneja código interno, número de serie, marca, modelo, año, tipo, cliente y estado operativo.

## Permisos
Ver: todos los roles · Crear/editar: Administrador y Supervisor.

## Pantallas
| URL | Función |
|---|---|
| `/equipos/` | Listado con búsqueda (código, serie, marca, modelo, propietario) y filtro por estado |
| `/equipos/nuevo/` | Alta. Admite `?cliente=<id>` para preseleccionar al propietario (lo usa la ficha del cliente) |
| `/equipos/<id>/` | **Ficha del equipo:** identificación, plan preventivo con su estado, **garantías** y **órdenes de trabajo**. Desde aquí se crea un plan, una garantía o una orden ya asociados al equipo |
| `/equipos/<id>/editar/` | Edición |

## Campos
Cliente (propietario), **código interno** (único), **número de serie** (único), tipo, marca, modelo, año, estado operativo, observaciones.

- **Código interno manual:** se escribe a mano al crear el equipo (por ejemplo `TR-001`), es obligatorio, único y se guarda en MAYÚSCULAS. Se puede corregir al editar. Aparece en el listado, la ficha y el mensaje de confirmación.
- **Número de serie:** admite letras, números y cualquier símbolo, y **siempre se guarda en MAYÚSCULAS** (si escribes `sn-12a` queda `SN-12A`). No puede repetirse, sin importar cómo lo escribas.
- **Marca y modelo:** igual que la serie, **siempre se guardan en MAYÚSCULAS**, al crear y al editar. Los espacios sobrantes al inicio y al final se quitan.
- **Tipo** (lista desplegable): CORTACESPED, DESMALEZADORA, MOTOSIERRA, FUMIGADORA, PULVERIZADOR, AHOYADORA, TRACTOR, GENERADOR, MOTOBOMBA, BOMBA (MOCHILA), CORTASETOS, HIDROLAVADORA, MONOCULTOR, PODADORA DE ALTURA, MOTOR ESTACIONARIO, TAMPER, TRONZADORA. Los equipos se muestran tal cual hasta que se editen y se elija un tipo de la lista.

**Estados:** Operativo · En mantenimiento · Fuera de servicio · Dado de baja.
- El estado se cambia **a mano** al editar el equipo (por ejemplo, *En mantenimiento* mientras está en el taller).
- Los equipos *dados de baja* no aparecen al registrar planes nuevos.

## Archivos
`models.py` · `forms.py` (el selector de cliente solo muestra clientes activos) · `views.py` · `urls.py` · `admin.py` · plantilla `templates/equipos/detalle.html`.
