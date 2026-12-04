# Módulo Inventario de repuestos y kardex

App: `inventario/` · Tablas: `inventario`, `kardex` · Prefijo: `/inventario/`

**Objetivo:** administrar repuestos con código, existencia, costo, stock mínimo y movimientos de entrada, salida y ajuste.

## Permisos
Ver: todos los roles · Crear/editar y registrar movimientos: Administrador y Técnico.

## Pantallas
| URL | Función |
|---|---|
| `/inventario/` | Listado de repuestos con búsqueda y filtro «Solo stock bajo» |
| `/inventario/nuevo/` | Alta. El **código interno se escribe a mano** (obligatorio y único). Se puede indicar la **existencia inicial** (queda como entrada en el kardex) |
| `/inventario/<id>/` | Ficha: existencia, costo, valor en bodega y últimos movimientos |
| `/inventario/<id>/editar/` | Edita datos, costo y stock mínimo. **No** permite cambiar la existencia |
| `/inventario/<id>/movimiento/` | Registra una entrada, salida o ajuste |
| `/inventario/kardex/` | Todos los movimientos, con filtro por tipo. La columna **Orden** muestra en qué orden de trabajo se usó cada salida |

## Costo y precio de venta
Cada repuesto guarda su **costo** y su **precio de venta**; la ficha muestra la ganancia por unidad (precio − costo).

## Unidad de medida
Hay tres: **Unidad**, **Pies** y **Onzas** (por defecto, Pies). Los repuestos se muestran tal cual hasta que se editen y se elija una de las tres.

Cada fila crea un repuesto con el código que defina el comando, unidad **Unidad**, **existencia 10** (registrada como entrada «Carga inicial de inventario» en el kardex) y el costo del archivo.

**Regla del precio de venta:** se usa el **mayor** entre el precio del archivo y el **costo + 10 %**. Así nunca se vende por debajo del costo y siempre queda al menos 10 % de ganancia. Costos y precios se redondean a 2 decimales.

- **Repetible:** si ya existe un repuesto con el mismo nombre se omite (no se duplica ni se cambia su existencia).
- **Avisos:** al terminar lista los precios que se ajustaron y los repuestos con costo de 0.01 (probablemente falta el costo real; corrígelo en *Editar*).

## Movimientos de kardex
La existencia solo cambia mediante movimientos, así siempre se sabe quién, cuándo y por qué.

| Tipo | Qué ingresas en «cantidad» | Resultado |
|---|---|---|
| **Entrada** | Cantidad que ingresa (compra, devolución) | Suma. Opcional: costo unitario nuevo → actualiza el costo del repuesto |
| **Salida** | Cantidad que sale | Resta. Se rechaza si no hay suficiente existencia (nunca queda negativa) |
| **Ajuste** | La existencia **real contada** | El sistema calcula la diferencia y la registra (puede ser + o −) |

Cada movimiento guarda: existencia anterior y posterior, costo, motivo y usuario. El kardex **no se edita ni se borra** (tampoco desde `/admin/`).

## Consumo en órdenes de trabajo
Los repuestos que se usan en una reparación se descuentan **desde la orden de trabajo** ([modulo_ordenes.md](modulo_ordenes.md)): se registra una salida en el kardex y queda ligada a la orden y al equipo. Si el repuesto se devuelve, se registra una entrada.

## Stock bajo
Un repuesto está en **Stock bajo** cuando `existencia ≤ stock mínimo`. Aparece en rojo en el listado y en el Inicio.
