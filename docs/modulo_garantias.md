# Módulo Garantías

App: `garantias/` · Tabla: `garantias` · Prefijo de URL: `/garantias/` · En el menú: **🔧 Mantenimiento ▾ → Garantías**

**Objetivo (CR-13):** registrar la garantía de cada equipo y poder comprobar, antes de marcar una reparación como garantía, que realmente aplica.

## Permisos
Ver: todos los roles · Crear/editar: Administrador y Supervisor.

## Pantallas
| URL | Función |
|---|---|
| `/garantias/` | Listado con búsqueda (equipo, marca, propietario, referencia) y filtro por estado |
| `/garantias/nueva/` | Alta. Admite `?equipo=<id>` (lo usa la ficha del equipo) |
| `/garantias/<id>/` | Ficha: cobertura, condiciones y órdenes que usaron la garantía |
| `/garantias/<id>/editar/` | Edición |

La **ficha del equipo** también muestra sus garantías y el botón «Nueva garantía».

## Campos
Equipo · referencia o documento (factura o certificado) · **inicio** y **fin** de la garantía · **condiciones** (qué cubre y qué no; obligatorias) · activa.

El **fin** no puede ser anterior al inicio. Un equipo puede tener varias garantías (de fábrica y extendida).

## Estado
Se calcula con la fecha de hoy, no se guarda:
- 🟢 **Vigente:** hoy está entre el inicio y el fin (ambos días incluidos).
- 🔵 **Por iniciar:** todavía no llega la fecha de inicio.
- 🔴 **Vencida:** ya pasó la fecha final.
- ⚪ **Inactiva:** la garantía fue anulada (se desmarca «Activa»).

## Validación antes de marcar una reparación como garantía
Al crear o editar una orden de trabajo con cobertura **Garantía**, `garantias/services.py → verificar_garantia` revisa:

| Qué se comprueba | Mensaje si falla |
|---|---|
| **Equipo cubierto:** la garantía es del mismo equipo de la orden | «La garantía es del equipo X, no cubre a Y» |
| **Activa:** no está anulada | «La garantía está anulada» |
| **Vigencia y fechas:** la *fecha de ingreso* del equipo está entre el inicio y el fin | «La garantía venció el…» / «La garantía inicia el…» |
| **Condiciones registradas:** tiene texto en condiciones | «La garantía no tiene condiciones registradas» |

Además, quien registra la orden debe **confirmar que la falla cumple las condiciones** de la garantía. Si algo falla, la orden no se guarda y se muestran **todos** los motivos. Al guardar queda la fecha de la validación.

La garantía se vuelve a revisar cuando la orden pasa a **En reparación** (por si se anuló mientras tanto). Una reparación en garantía no lleva cotización y su total **no se cobra** al cliente.

## Archivos
`models.py` · `services.py` (la regla) · `forms.py` · `views.py` · `urls.py` · `admin.py` · `tests.py` · plantilla `templates/garantias/detalle.html`.
