# Módulo Mantenimiento: plan preventivo

App: `mantenimiento/` · Tabla: `plan_mantenimiento` · Prefijo: `/mantenimiento/`

**Objetivo:** programar el mantenimiento preventivo de cada equipo **por fecha** y avisar cuándo toca.

> Las **reparaciones** (órdenes de trabajo, técnicos, repuestos, costos, cotización y garantía) están en sus propios módulos: [Órdenes de trabajo](modulo_ordenes.md) y [Garantías](modulo_garantias.md).

## Permisos
Ver: todos los roles · Crear/editar: Administrador y Técnico.

## Plan preventivo — `/mantenimiento/planes/`
Un equipo puede tener varios planes (p. ej. «Cambio de aceite», «Revisión pre-cosecha»).

| Pantalla | Función |
|---|---|
| `/mantenimiento/planes/` | Listado con búsqueda (equipo, marca o nombre del plan), estado de cada plan y botón **Editar** por plan |
| `/mantenimiento/planes/nuevo/` | Crear un plan. Admite `?equipo=<id>` para preseleccionar el equipo (lo usa la ficha del equipo) |
| `/mantenimiento/planes/<id>/editar/` | Editar un plan |

En el menú, **🔧 Mantenimiento ▾** es un desplegable con: **Plan preventivo** (esta lista), **Órdenes de trabajo** ([modulo_ordenes.md](modulo_ordenes.md)), **Garantías** ([modulo_garantias.md](modulo_garantias.md)) y **Tarifas de mano de obra** (solo Administrador).

### Qué se llena
- **Equipo** y **servicio** del plan (p. ej. «Cambio de aceite y filtros»), con una descripción opcional.
- **Se repite cada (días):** cada cuántos días hay que repetir el mantenimiento.
- **Último mantenimiento (fecha):** cuándo se hizo por última vez.
- **Avisar con (días):** con cuánta anticipación pasa a «Próximo» (por defecto 15).
- **Activo:** un plan inactivo no genera avisos.

La próxima fecha es `último mantenimiento + N días`.

### Estado del plan
Se calcula en el momento, no se guarda:
- 🔴 **Vencido:** la próxima fecha ya pasó.
- 🟡 **Próximo:** faltan los días de aviso o menos (incluye el día de hoy).
- 🟢 **Al día.** · ⚪ **Inactivo.**

### Cómo se «reinicia» un plan
Cuando se realiza el mantenimiento, **edita el plan y cambia «Último mantenimiento (fecha)»** por la fecha en que se hizo: la próxima fecha se recalcula sola y el plan vuelve a «Al día».

### Dónde se ven los planes
- **Inicio:** los planes *vencidos* y *próximos* aparecen en «Mantenimientos preventivos por atender», y su cantidad en el indicador «Mantenimientos por atender».
- **Ficha del equipo:** muestra los planes de ese equipo con su estado y el botón «Nuevo plan».

