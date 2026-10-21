# Módulo Panel (pantalla de inicio)

App: `panel/` · Sin tablas propias · URL: `/`

Pantalla que se ve al iniciar sesión. Resume lo que requiere atención:

- **Indicadores:** clientes activos, equipos registrados (sin los dados de baja) y **mantenimientos por atender** (planes vencidos o próximos).
- **Mantenimientos preventivos por atender:** planes *vencidos* y *próximos*, los vencidos primero (hasta 8). Cada uno enlaza a la ficha del equipo.
- **Repuestos con stock bajo** (hasta 8).

Es de solo lectura y la ven todos los roles. Los datos se calculan en cada visita (`panel/views.py`).
