# Módulo Reportes

App: `reportes/` · Sin tablas propias · Prefijo de URL: `/reportes/` · En el menú: **📊 Control ▾ → Reportes del taller**

**Objetivo (CR-18):** ver cómo va el taller en un período: cuántas órdenes entran y salen, cuánto tardan, cuánto cuestan y cuánto se cobra, qué técnicos trabajan más y qué repuestos se gastan.

Todo se **calcula al momento** con los datos de las órdenes; no se guarda nada. Para los costos se usan los valores que quedaron guardados en cada orden (no las tarifas ni los precios de hoy).

## Permisos
Ver: **Administrador** y **Supervisor** (módulo `reportes` en `cuentas/permisos.py`). El Técnico no ve el menú y recibe 403.

## Pantallas
| URL | Función |
|---|---|
| `/reportes/` | Resumen del período. Filtro `?desde=aaaa-mm-dd&hasta=aaaa-mm-dd` (por defecto, del día 1 del mes a hoy). Si las fechas vienen al revés se acomodan; si no son válidas se ignoran |
| `/reportes/ordenes.csv` | Descarga las órdenes del período en CSV (separador `;`, se abre directo en Excel) |

## Qué muestra
| Bloque | Cómo se calcula |
|---|---|
| Órdenes **creadas** | Por fecha de creación |
| **Finalizadas** · **Entregadas** | Por fecha de finalización / de entrega |
| **Canceladas** | Cambios de estado a «Cancelada» dentro del período |
| **Días promedio de reparación** | Desde la fecha de ingreso del equipo hasta que se finaliza la orden (solo las finalizadas del período) |
| **Costos** de las finalizadas | Mano de obra, repuestos (a precio de venta, con su costo de bodega y margen), otros cargos, total trabajado, **cobrado a clientes** y **absorbido por garantía** |
| **Cotizaciones** | Emitidas, aprobadas, rechazadas, pendientes y **tasa de aprobación** (aprobadas entre las respondidas) |
| Por **estado**, **severidad**, **prioridad** y **cobertura** | Conteo de las órdenes creadas en el período |
| **Horas por técnico** | Horas e importe de las líneas de mano de obra del período |
| **Repuestos más usados** | Los 5 con más cantidad consumida (los devueltos no cuentan) |
| **Equipos con más órdenes** | Los 5 con más órdenes en el período |

## CSV de órdenes
Columnas: Orden, Equipo, Cliente, Estado, Prioridad, Severidad, Cobertura, Ingreso, Finalizada, Entregada, Mano de obra, Repuestos, Otros cargos, Total orden y A cobrar. Fechas `dd/mm/aaaa`.

**Seguridad:** cualquier texto que empiece con `=`, `+`, `-` o `@` se guarda con un apóstrofo delante (`reportes/services.py → _celda`). Así, un nombre malicioso como `=HYPERLINK(...)` no se ejecuta como fórmula al abrir el archivo en Excel.

## Archivos
`services.py` (las métricas y las filas del CSV) · `views.py` · `urls.py` · `apps.py` · `tests.py` · plantilla `templates/reportes/resumen.html`.

## Reporte en PDF

`/reportes/resumen.pdf?desde=aaaa-mm-dd&hasta=aaaa-mm-dd` genera las mismas métricas de la pantalla (resumen, costos, cotizaciones, estados, horas por técnico, repuestos y equipos). Botón «📄 Reporte (PDF)». Solo Administrador y Supervisor. Contenido en `reportes/pdf.py`.
