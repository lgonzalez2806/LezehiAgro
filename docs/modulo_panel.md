# Módulo Panel (pantalla de inicio)

App: `panel/` · Sin tablas propias · URL: `/` y `/alertas/`

Pantalla que se ve al iniciar sesión. Resume lo que requiere atención:

- **Indicadores:** clientes activos, equipos registrados (sin los dados de baja), **mantenimientos por atender** (planes vencidos o próximos) y **órdenes de trabajo abiertas**.
- **🚨 Alertas operativas:** las 8 más urgentes de todos los módulos, con el total y cuántas son urgentes. «Ver todas» abre `/alertas/`.
- **Mantenimientos preventivos por atender:** planes *vencidos* y *próximos*, los vencidos primero (hasta 8). Cada uno enlaza a la ficha del equipo.
- **Órdenes de trabajo abiertas:** las 8 con horario más próximo, con su prioridad y estado.
- **Repuestos con stock bajo** (hasta 8).

Es de solo lectura y la ven todos los roles. Los datos se calculan en cada visita (`panel/views.py`).

## Alertas operativas (`/alertas/`)

**Objetivo (CR-17):** reunir en una sola lista lo que hay que atender hoy. Menú: **📊 Control ▾ → Alertas operativas**. Se calculan en `panel/alertas.py`; la pantalla se puede filtrar por categoría (`?tipo=preventivo|inventario|garantia|orden`).

| Categoría | Alerta | Nivel |
|---|---|---|
| Mantenimiento preventivo | Plan **vencido** | Urgente |
| | Plan **próximo** a vencer (dentro de su aviso) | Atender |
| Inventario | Repuesto **agotado** (existencia 0) | Urgente |
| | Repuesto con **stock bajo** (≤ stock mínimo) | Atender |
| Garantías | Vence en **7 días o menos** | Urgente |
| | Vence en **30 días o menos** | Atender |
| Órdenes | **Atrasada**: pasó su fin programado y sigue abierta | Urgente |
| | Prioridad alta o urgente **sin técnico** asignado (Borrador) | Atender |
| | Cotización **vencida** sin respuesta del cliente | Atender |
| | Orden **finalizada** hace 3 días o más y **sin entregar** | Aviso |

Primero salen las urgentes. Para cambiar los plazos, edita `DIAS_AVISO_GARANTIA` (30) y `DIAS_SIN_ENTREGAR` (3) en `panel/alertas.py`. Cada alerta enlaza a la ficha donde se resuelve.
