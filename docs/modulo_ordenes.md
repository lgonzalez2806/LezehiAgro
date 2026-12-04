# Módulo Órdenes de trabajo

App: `ordenes/` · Prefijo de URL: `/ordenes/` · En el menú: **🔧 Mantenimiento ▾ → Órdenes de trabajo**

**Objetivo:** llevar cada reparación desde que el equipo ingresa hasta que se entrega: quién la hace y cuándo, qué falla tiene, qué repuestos y horas se usan, cuánto cuesta, si no está cubierta que el cliente la apruebe antes de reparar, y al final dejar el **cierre técnico**, las **evidencias** y el **acta de entrega**.

## Requisitos que cubre

| Código | Requisito | Dónde está |
|---|---|---|
| CR-06 | Ciclo de orden de trabajo | `models.py → OrdenTrabajo.Estado`, `services.py → TRANSICIONES / cambiar_estado`, tabla `orden_cambios_estado` |
| CR-07 | Asignación de técnicos | `models.py → Asignacion`, `services.py → asignar_tecnico / ordenes_en_conflicto` |
| CR-08 | Diagnóstico y severidad | Campos de `OrdenTrabajo`, `forms.py → DiagnosticoForm` |
| CR-09 | Inventario de repuestos | Ya existía en [Inventario](modulo_inventario.md) (código, existencia, costo, stock mínimo, entradas, salidas y ajustes) |
| CR-10 | Consumo de repuestos | `services.py → consumir_repuesto / devolver_repuesto`, tabla `orden_consumos` |
| CR-11 | Costeo de la orden | `ManoObra`, `OtroCargo`, `Tarifa` y las propiedades de costo de `OrdenTrabajo` |
| CR-12 | Cotización y aprobación | `models.py → Cotizacion`, `services.py → crear_cotizacion / responder_cotizacion` |
| CR-13 | Validación de garantía | `OrdenForm` + [módulo Garantías](modulo_garantias.md) |
| CR-15 | Evidencias de la orden | `models.py → Evidencia`, `services.py → agregar_evidencia / eliminar_evidencia`, `validadores.py`, tabla `orden_evidencias` |
| CR-16 | Cierre técnico | `models.py → CierreTecnico`, `services.py → registrar_cierre` (y la condición de finalizar en `cambiar_estado`), tabla `orden_cierres_tecnicos` |
| CR-17 | Alertas operativas | En el [módulo Panel](modulo_panel.md) (`panel/alertas.py`) |
| CR-18 | Reportes y métricas | [módulo Reportes](modulo_reportes.md) |
| CR-19 | Entrega al cliente | `models.py → Entrega`, `services.py → registrar_entrega`, acta imprimible, tabla `orden_entregas` |
| CR-20 | Auditoría y trazabilidad | [módulo Auditoría](modulo_auditoria.md); la ficha de la orden enlaza a «🔎 Trazabilidad» |

## Permisos

Definidos en `cuentas/permisos.py`. Este módulo tiene **tres** acciones:

| Acción | Quién | Qué permite |
|---|---|---|
| `ver` | Todos los roles | Consultar órdenes |
| `gestionar` | Administrador y Supervisor | Crear y editar la orden, asignar técnicos, cotizar y registrar la respuesta del cliente, **entregar** y **cancelar** |
| `operar` | Administrador y Técnico | Diagnóstico, repuestos, horas, otros cargos, **cierre técnico** y avanzar el trabajo (diagnóstico → reparación → prueba → finalizada) |

Un **Técnico solo opera las órdenes en las que está asignado**. Las tarifas de mano de obra las administra solo el Administrador.

Las **evidencias** (fotos y PDF) las suben y quitan quien opera la orden **y** quien la gestiona (por ejemplo, el Supervisor al recibir el equipo).

## Pantallas

| URL | Función |
|---|---|
| `/ordenes/` | Listado con búsqueda (número, equipo, cliente, falla) y filtro por estado, «Solo abiertas» o «Mis órdenes» |
| `/ordenes/nueva/` | Crear la orden (nace en **Borrador**). Admite `?equipo=<id>` (lo usa la ficha del equipo) |
| `/ordenes/<id>/` | **Ficha de la orden:** recorrido, botones del siguiente paso, técnicos, diagnóstico, cotización, repuestos, horas, cargos, costeo e historial |
| `/ordenes/<id>/editar/` | Editar (no si está finalizada, entregada o cancelada) |
| `/ordenes/<id>/tecnicos/asignar/` | Asignar un técnico |
| `/ordenes/<id>/diagnostico/` | Registrar el diagnóstico |
| `/ordenes/<id>/cotizar/` | Crear la cotización |
| `/ordenes/<id>/cotizaciones/<id>/responder/` | Registrar si el cliente aprobó o rechazó |
| `/ordenes/<id>/repuestos/consumir/` | Consumir un repuesto |
| `/ordenes/<id>/horas/nueva/` | Registrar horas de mano de obra |
| `/ordenes/<id>/cargos/nuevo/` | Agregar otro cargo |
| `/ordenes/<id>/evidencias/nueva/` | Subir una foto o PDF |
| `/ordenes/<id>/evidencias/<id>/archivo/` | Ver o descargar la evidencia (solo con sesión; `?descargar=1` la baja) |
| `/ordenes/<id>/cierre/` | Registrar o corregir el cierre técnico (orden «En prueba») |
| `/ordenes/<id>/entrega/` | Registrar la entrega y su acta (orden «Finalizada») |
| `/ordenes/<id>/entrega/acta/` | Acta de entrega lista para imprimir |
| `/ordenes/tarifas/` | Tarifas de mano de obra (solo Administrador) |

Los botones de quitar, devolver y cambiar de estado envían un POST a `/ordenes/<id>/estado/`, `…/tecnicos/<id>/quitar/`, `…/repuestos/<id>/devolver/`, `…/horas/<id>/eliminar/` y `…/cargos/<id>/eliminar/`.

## CR-06 · Ciclo de la orden

**Borrador → Asignada → En diagnóstico → Esperando aprobación → En reparación → En prueba → Finalizada → Entregada**, y **Cancelada**.

| Desde | Puede pasar a | Condición |
|---|---|---|
| Borrador | Asignada | Tiene al menos un técnico y ninguno choca de horario |
| Borrador | Cancelada | Escribir el motivo |
| Asignada | En diagnóstico · Cancelada | — |
| En diagnóstico | Esperando aprobación | Cobra al cliente, diagnóstico completo y una cotización pendiente |
| En diagnóstico | En reparación | Diagnóstico completo y: (cliente) cotización **aprobada** o (garantía) garantía válida |
| En diagnóstico | Cancelada | Escribir el motivo |
| Esperando aprobación | En reparación | Cotización aprobada |
| Esperando aprobación | En diagnóstico | Para volver a cotizar (por ejemplo, el cliente la rechazó) |
| Esperando aprobación | Cancelada | Escribir el motivo |
| En reparación | En prueba · Cancelada | — |
| En prueba | Finalizada | Diagnóstico completo y **cierre técnico** registrado con la prueba final satisfactoria |
| En prueba | En reparación | La prueba falló (el cierre técnico anterior queda sin validez y se debe confirmar de nuevo) |
| Finalizada | Entregada | **Acta de entrega** registrada (quién recibe, su documento y la conformidad) |
| Entregada · Cancelada | — | Estados finales |

- Los pasos **Asignada, Entregada y Cancelada** los hace quien **gestiona**; los demás, quien **opera**.
- **Entregar** no es un botón simple: abre el formulario del acta de entrega (ver «Entrega al cliente»).
- Cada cambio queda en el **historial** con fecha, usuario y nota (`orden_cambios_estado`). El estado **no se edita a mano**: solo cambia con los botones.
- Si una regla no se cumple, la pantalla muestra el motivo y no cambia nada.
- El **número** (`OT-0001`, `OT-0002`…) se genera solo al crear la orden.

## CR-07 · Asignación de técnicos

- Una orden puede tener **uno o más técnicos**. Solo se pueden asignar usuarios **activos con rol Técnico**.
- Cada orden tiene un **horario programado** (inicio y fin).
- **Choque de horario:** un técnico no puede estar en dos órdenes cuyos horarios se crucen. Dos horarios chocan si `inicio_A < fin_B` y `inicio_B < fin_A`; si uno termina justo cuando empieza el otro, **no** chocan.
- Solo ocupan horario las órdenes **Asignada, En diagnóstico, Esperando aprobación, En reparación y En prueba**. Borrador, Finalizada, Entregada y Cancelada no bloquean al técnico.
- Se revisa **al asignar**, **al pasar la orden a Asignada** (otra orden pudo ocupar el horario mientras era borrador) y **al cambiar el horario** de una orden con técnicos.
- Una orden ya asignada conserva siempre al menos un técnico.

## CR-08 · Diagnóstico y severidad

- Al **crear** la orden se registra la **falla reportada** y la **prioridad** (Baja, Media, Alta, Urgente).
- En **En diagnóstico**, el técnico registra: **diagnóstico técnico**, **causa probable**, prioridad, **severidad** (Leve, Moderada, Grave, Crítica) y **condición del equipo antes de reparar** (Funciona con normalidad, Funciona con fallas, No funciona, Riesgo de seguridad).
- Sin esos cuatro datos (diagnóstico, causa, severidad, condición) **no se puede cotizar ni reparar**. La ficha avisa qué falta.

## CR-09 y CR-10 · Repuestos

- El inventario (código, existencia, costo, stock mínimo y movimientos) está en el módulo [Inventario](modulo_inventario.md).
- **Consumir un repuesto** en la orden (solo en diagnóstico, reparación o prueba) registra una **salida en el kardex** que descuenta la existencia, y crea una línea en `orden_consumos` ligada a la **orden**, al **equipo** y al movimiento del kardex.
- Si no hay existencia suficiente, no se descuenta nada y se muestra el aviso.
- En el **Kardex**, la columna **Orden** indica en qué orden se usó cada salida.
- **Devolver** un repuesto no usado hace una entrada en el kardex; la línea queda marcada «devuelto» y deja de contar en el costo.

## CR-11 · Costeo

| Concepto | Cómo se calcula |
|---|---|
| Mano de obra | horas × tarifa por hora de cada línea |
| Repuestos | cantidad × **precio de venta** del repuesto (el costo de bodega se muestra aparte, solo informativo) |
| Otros cargos | transporte, insumos menores, servicios de terceros |
| **Total de la orden** | suma de los tres |
| **A cobrar al cliente** | el total; **0** si la reparación es en garantía |

**El costo aplicado no cambia:** al registrar horas se **copia** el valor y el nombre de la tarifa, y al consumir un repuesto se copian su costo y su precio. Si después cambias una tarifa o un precio, las líneas ya registradas conservan lo que se aplicó.

Las tarifas se crean en **Mantenimiento → Tarifas de mano de obra** (solo Administrador). Horas, repuestos y cargos se pueden agregar solo mientras la orden está en diagnóstico, reparación o prueba. Una línea de horas o de cargos equivocada se puede quitar.

## CR-12 · Cotización y aprobación

Aplica a las órdenes que **cobran al cliente** (reparaciones no cubiertas).

1. En **En diagnóstico** (con el diagnóstico completo) se **crea una cotización**: trabajos, mano de obra, repuestos y otros cargos estimados, y cuántos días es válida (por defecto 15).
2. La orden se **envía a aprobación** (**Esperando aprobación**).
3. Se **registra la respuesta del cliente**: aprobó o rechazó, nombre de quien responde y una observación.
4. **Sin una cotización aprobada no se puede iniciar la reparación.**

Reglas: solo hay una cotización pendiente a la vez; una cotización **vencida no se puede aprobar** (se hace una nueva); si el cliente rechaza, la orden vuelve a diagnóstico para cotizar de nuevo o se cancela. Si el total real supera la cotización aprobada, la ficha muestra un aviso.

Las reparaciones **en garantía** no llevan cotización ni aprobación.

## CR-13 · Garantía

Una orden puede ser **Cobra al cliente** o **Garantía**. Para marcar **Garantía** hay que elegir la garantía registrada y el sistema comprueba **equipo cubierto, garantía activa, vigencia con la fecha de ingreso y condiciones registradas**, además de que se confirme que la falla cumple esas condiciones. Detalle en [modulo_garantias.md](modulo_garantias.md). La garantía se vuelve a revisar al iniciar la reparación.

## Evidencias (fotos y PDF)

Respaldan la orden: cómo llegó el equipo (**Antes de reparar**), el trabajo (**Durante**), cómo quedó (**Después**) u **Otro documento**.

- Se suben desde la ficha, tarjeta **«Evidencias»**, mientras la orden **no esté entregada ni cancelada**. Cada evidencia guarda tipo, descripción, quién la subió y cuándo.
- **Qué se acepta:** JPG, PNG, WEBP y PDF de hasta **5 MB**. No se confía en el nombre: se revisa la extensión, el tamaño y los **primeros bytes del archivo** (un `.exe` renombrado a `.png` se rechaza).
- **Cómo se guarda:** en `media/evidencias/aaaa/mm/` con un **nombre aleatorio**; el nombre original solo se muestra. La carpeta `media/` no se sube a GitHub (ver `.gitignore`).
- **Quién las ve:** los archivos **no tienen URL pública**. Se entregan por la vista `ordenes:evidencia_archivo`, que exige sesión iniciada, y solo si la evidencia pertenece a esa orden.
- Al quitar una evidencia también se borra el archivo del disco.

## Cierre técnico

Es el resumen técnico de lo hecho. Se registra con el botón **«Registrar cierre»** cuando la orden está **En prueba** y tiene: **trabajo realizado**, **resultado de las pruebas**, la casilla **«la prueba final fue satisfactoria»** y, si se quiere, **recomendaciones al cliente**.

- **Es requisito para finalizar:** sin cierre, o con la prueba marcada como no satisfactoria, el botón «Finalizar» muestra el motivo y no avanza.
- Depende del diagnóstico (CR-08): si el diagnóstico está incompleto no se puede cerrar ni finalizar.
- Se puede **corregir** mientras la orden siga en prueba (siempre hay un solo cierre por orden).
- Si la prueba falla y la orden vuelve a **En reparación**, el cierre anterior queda marcado como no satisfactorio y hay que confirmarlo otra vez.

## Entrega al cliente

El botón **«Entregar al cliente»** de una orden **Finalizada** (solo quien gestiona) abre el **acta de entrega**:

| Dato | Detalle |
|---|---|
| Nombre y documento de quien recibe | Obligatorios |
| Cliente conforme | Casilla; si **no** está conforme, la observación es obligatoria |
| Observaciones | Texto libre |
| Total cobrado | Se guarda el total del momento (0 si fue en garantía) |

Al guardar, la orden pasa a **Entregada** (ya no se modifica) y queda registrada la fecha y quién entregó. La ficha muestra la tarjeta «Entrega al cliente» y el botón **🖨️ Acta de entrega**, una hoja lista para imprimir con espacio para las firmas. No se puede entregar dos veces.

## Tablas

| Tabla | Para qué sirve | Campos principales |
|---|---|---|
| `ordenes_trabajo` | La orden | numero, equipo, estado, fecha_ingreso, inicio/fin_programado, falla_reportada, diagnostico, causa_probable, prioridad, severidad, condicion_equipo, tipo_cobertura, garantia, garantia_condiciones_ok, garantia_validada_en, creada_por, fechas de finalización y entrega |
| `orden_cambios_estado` | Historial de estados | orden, estado_anterior, estado_nuevo, fecha, usuario, nota |
| `orden_asignaciones` | Técnicos de la orden | orden, tecnico, fecha_asignacion, asignado_por (un técnico no se repite en la misma orden) |
| `orden_cotizaciones` | Cotizaciones | orden, detalle, mano_obra, repuestos, otros_cargos, vigencia_dias, estado, respondida_por, respondida_en, respuesta_nota |
| `orden_consumos` | Repuestos usados | orden, equipo, repuesto, cantidad, costo_unitario, precio_unitario, kardex, kardex_devolucion |
| `orden_mano_obra` | Horas | orden, tecnico, descripcion, horas, tarifa_nombre, tarifa_hora |
| `orden_otros_cargos` | Otros cargos | orden, descripcion, monto |
| `tarifas` | Tarifas por hora | nombre, valor_hora, activa |
| `orden_evidencias` | Fotos y PDF | orden, tipo, descripcion, archivo, nombre_original, subido_por, fecha |
| `orden_cierres_tecnicos` | Cierre técnico (uno por orden) | orden, trabajo_realizado, resultado_pruebas, pruebas_ok, recomendaciones, cerrado_por, fecha |
| `orden_entregas` | Acta de entrega (una por orden) | orden, recibido_por, documento_recibe, conforme, observaciones, total_cobrado, entregada_por, fecha |

Relaciones: 1 equipo → muchas órdenes; 1 orden → muchos técnicos, cotizaciones, consumos, horas, cargos y evidencias; 1 orden → un cierre técnico y una entrega; 1 garantía → muchas órdenes; 1 consumo ↔ 1 movimiento del kardex.

## Archivos

| Archivo | Qué contiene |
|---|---|
| `models.py` | Las 11 tablas, los estados y el cálculo de costos |
| `services.py` | Las reglas: transiciones, choque de horarios, consumo de repuestos, cotización, horas, evidencias, cierre técnico y entrega |
| `validadores.py` | Validación de los archivos de evidencia (extensión, tamaño y contenido real) |
| `forms.py` | `OrdenForm` (con la validación de garantía), `DiagnosticoForm`, asignación, cotización, respuesta, consumo, horas, cargo y tarifa |
| `views.py` | Listado, ficha, alta/edición y una vista por cada acción |
| `urls.py` · `admin.py` · `tests.py` | Rutas, administración y pruebas (una clase por requisito CR) |
| `templates/ordenes/` | `detalle.html` (ficha), `accion.html` (formulario de cada acción) y `acta.html` (acta de entrega imprimible) |

## Probarlo
`python manage.py seed_demo` crea tarifas, garantías y **4 órdenes de ejemplo**: una esperando aprobación del cliente, una en reparación por garantía (con repuesto y horas), un borrador y una **ya entregada** (con cierre técnico y acta, útil para ver los reportes). Entra como `supervisor_demo` (crea y asigna) y como `tecnico_demo` (diagnostica y registra el trabajo).

## PDF de la orden y de la cotización

| Pantalla | Ruta | Contenido |
|---|---|---|
| Orden en PDF | `/ordenes/<id>/pdf/` | Datos, diagnóstico, técnicos, cotizaciones, repuestos, mano de obra, otros cargos, resumen de costos, cierre técnico y entrega |
| Acta de entrega en PDF | `/ordenes/<id>/entrega/acta.pdf` | Datos, trabajo realizado, pruebas, total cobrado, quién recibe, conformidad y líneas de firma (404 si aún no hay acta) |
| Cotización en PDF | `/ordenes/<id>/cotizaciones/<id>/pdf/` | Trabajos cotizados, valores estimados, vigencia, respuesta del cliente y línea de firma |

Botón «📄 PDF» en la ficha de la orden y en cada fila de cotización. Mismo permiso que ver la orden. Generador: `comun/pdf.py` (reportlab); contenido: `ordenes/pdf.py`.
