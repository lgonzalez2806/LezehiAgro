# Módulo Auditoría

App: `auditoria/` · Tabla: `auditoria` · Prefijo de URL: `/auditoria/` · En el menú: **📊 Control ▾ → Auditoría**

**Objetivo (CR-20):** dejar constancia automática de **quién hizo qué, cuándo, sobre qué y desde dónde**, en todos los módulos operativos, para poder reconstruir la historia de cualquier orden, equipo o repuesto.

## Permisos
Consultar: **Administrador** y **Supervisor** (módulo `auditoria`). Es **solo lectura**: no hay pantalla para editar ni borrar registros, y tampoco desde el administrador de Django (`admin.py` los bloquea).

## Qué se registra
Se audita **todo lo que se guarda** en: clientes, equipos, mantenimiento, inventario (repuestos y kardex), garantías, órdenes de trabajo (y todas sus partes: técnicos, cotizaciones, repuestos, horas, cargos, evidencias, cierre técnico y entrega) y usuarios/roles.

| Acción | Cuándo |
|---|---|
| **Creó** | Se crea un registro. Guarda los valores con que nació |
| **Modificó** | Cambia un campo. Guarda **solo lo que cambió**, con el valor anterior y el nuevo. Si se guarda sin cambios, no deja rastro |
| **Eliminó** | Se borra un registro. Guarda los valores que tenía |
| **Inició sesión · Cerró sesión** | Acceso al sistema |
| **Intento de acceso fallido** | Usuario o contraseña incorrectos (se guarda el usuario que se intentó, **nunca la contraseña**) |

Cada fila trae: fecha y hora, usuario, acción, módulo, registro afectado, **referencia** y dirección IP.

## Trazabilidad por referencia
La **referencia** junta todo lo que pertenece a un mismo trabajo: el número de la orden (`OT-0001`) agrupa la orden, sus cambios de estado, técnicos, cotizaciones, consumos, horas, cierre y entrega; los equipos usan su código interno y los repuestos su código. Con `?ref=OT-0001` se ve **toda la historia de una orden en orden cronológico**. La ficha de cada orden tiene el botón **🔎 Trazabilidad** que abre ese filtro.

## Pantallas
| URL | Función |
|---|---|
| `/auditoria/` | Listado paginado con filtros: texto (usuario, registro o referencia), acción, módulo, rango de fechas y `ref` |
| `/auditoria/<id>/` | Detalle: quién, cuándo, IP y la tabla **antes / después** de cada campo |

## Cómo funciona
1. `auditoria/middleware.py` recuerda la petición en curso para saber **quién** hace el cambio sin pasar el usuario a mano. Debe ir después de `AuthenticationMiddleware` en `settings.MIDDLEWARE`.
2. `auditoria/senales.py` conecta las señales de Django (`pre_save`, `post_save`, `post_delete` y las de inicio/cierre de sesión) a todos los modelos de `APPS_AUDITADAS`. Para auditar otra app, agrégala a esa lista.
3. Lo que se hace fuera de una pantalla (comandos como `seed_demo` o la consola) queda con el usuario **«sistema»**.

## Seguridad y límites
- **Nunca se guardan contraseñas** (`CAMPOS_OCULTOS`: `password` y `last_login`).
- La IP sale de `REMOTE_ADDR`; no se usa `X-Forwarded-For` porque el cliente lo puede falsificar. Si publicas el sistema detrás de un proxy (por ejemplo Cloudflare Tunnel), configura el proxy de confianza antes de depender de la IP.
- Las operaciones masivas de Django (`queryset.update()`, `bulk_create()`) **no disparan señales** y por tanto no quedan registradas; el sistema no las usa en las pantallas.
- Si se borra un usuario, sus registros se conservan (el nombre queda guardado como texto).

## Archivos
`models.py` (tabla `auditoria`) · `middleware.py` · `senales.py` (la regla) · `views.py` · `urls.py` · `admin.py` (solo lectura) · `apps.py` · `tests.py` · plantillas `templates/auditoria/lista.html` y `detalle.html`.
