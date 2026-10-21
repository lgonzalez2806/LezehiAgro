# Base de datos

Motor: **SQLite** (archivo `db.sqlite3`, se crea con `python manage.py migrate`).
Son 7 tablas propias; el nombre físico de cada una se fija con `db_table` en su modelo.

## Diagrama de relaciones

```mermaid
erDiagram
    roles ||--o{ usuarios : "1 rol -> muchos usuarios"
    clientes ||--o{ equipos : "1 cliente -> muchos equipos"
    equipos ||--o{ plan_mantenimiento : "1 equipo -> muchos planes"
    inventario ||--o{ kardex : "movimientos"
    usuarios ||--o{ kardex : "registró el movimiento"
```

Regla de lectura: `A ||--o{ B` = una fila de A tiene muchas de B.

## Tablas y campos

Todas las tablas tienen además una clave primaria `id` autonumérica.
Las **claves foráneas** terminan en `_id` en la base de datos y se llaman igual que la tabla relacionada en el modelo (p. ej. `cliente`).

### `roles` — `cuentas.Rol`
| Campo | Tipo | Descripción |
|---|---|---|
| codigo | texto único | `ADMIN`, `TECNICO` o `SUPERVISOR` (lo usa el código para dar permisos) |
| nombre | texto único | Nombre visible |
| descripcion | texto | Qué puede hacer el rol |
| activo | sí/no | Un rol inactivo no da permisos |

### `usuarios` — `cuentas.Usuario`
Hereda de `AbstractUser` de Django (usuario, contraseña cifrada, nombre, apellido, `is_active`, `is_staff`…).
| Campo propio | Tipo | Descripción |
|---|---|---|
| email | correo único | Correo del usuario |
| telefono | texto | Teléfono |
| **rol** | FK → roles | Rol que define sus permisos (protegido: no se puede borrar un rol con usuarios) |

### `clientes` — `clientes.Cliente`
| Campo | Tipo | Descripción |
|---|---|---|
| tipo | opción | Persona natural / Empresa |
| nombre | texto | Nombre o razón social |
| documento | texto único | Cédula o RUC |
| telefono, correo, direccion, contacto | texto | Datos de contacto |
| notas | texto largo | Observaciones |
| activo | sí/no | Cliente activo |
| fecha_registro | fecha y hora | Automática |

### `equipos` — `equipos.Equipo`
| Campo | Tipo | Descripción |
|---|---|---|
| **cliente** | FK → clientes | Propietario |
| codigo_interno | texto único | **Automático** (EQ-0001, EQ-0002…); no se escribe a mano |
| numero_serie | texto único | Número de serie del fabricante. Admite cualquier carácter y **se guarda en MAYÚSCULAS** |
| tipo | opción | CORTACESPED, DESMALEZADORA, MOTOSIERRA, FUMIGADORA, PULVERIZADOR, AHOYADORA, TRACTOR, GENERADOR, MOTOBOMBA, BOMBA (MOCHILA), CORTASETOS, HIDROLAVADORA, MONOCULTOR, PODADORA DE ALTURA, MOTOR ESTACIONARIO, TAMPER, TRONZADORA |
| marca, modelo | texto | **Se guardan en MAYÚSCULAS** |
| anio | número | Año del equipo |
| estado | opción | Operativo, En mantenimiento, Fuera de servicio, Dado de baja |
| observaciones, fecha_registro | | |

### `plan_mantenimiento` — `mantenimiento.PlanMantenimiento`
| Campo | Tipo | Descripción |
|---|---|---|
| **equipo** | FK → equipos | Equipo al que aplica |
| nombre, descripcion | texto | Ej.: «Cambio de aceite y filtros» |
| intervalo_dias | número | Cada cuántos días se repite el mantenimiento |
| ultima_fecha | fecha | Cuándo se hizo el último mantenimiento |
| aviso_dias | número | Con cuántos días de anticipación pasa a «Próximo» (por defecto 15) |
| activo | sí/no | |

*Calculados (no se guardan):* `proxima_fecha` (= última fecha + intervalo), `dias_restantes`, `estado` (Vencido / Próximo / Al día / Inactivo).

### `inventario` — `inventario.Repuesto`
| Campo | Tipo | Descripción |
|---|---|---|
| codigo | texto único | **Automático** (REP-0001, REP-0002…); código interno, no se escribe a mano |
| nombre, descripcion | texto | |
| unidad | opción | **Unidad**, **Pies** u **Onzas** (por defecto Pies) |
| existencia | decimal | **Solo cambia con movimientos de kardex** (no se edita a mano) |
| costo | decimal | Costo unitario (se actualiza con el costo de la última entrada, si se indica) |
| precio_venta | decimal | Precio al que se vende. *Calculado:* `margen` = precio de venta − costo |
| stock_minimo | decimal | Por debajo o igual a este valor se marca «Stock bajo» |
| ubicacion, activo | | |

### `kardex` — `inventario.Kardex`
Registro histórico de movimientos; **no se edita ni se borra**.
| Campo | Tipo | Descripción |
|---|---|---|
| **repuesto** | FK → inventario | |
| fecha | fecha y hora | Automática |
| tipo | opción | Entrada, Salida, Ajuste |
| cantidad | decimal con signo | `+` aumenta la existencia, `-` la reduce |
| existencia_anterior / existencia_posterior | decimal | Saldo antes y después (trazabilidad) |
| costo_unitario | decimal | Costo vigente en ese momento |
| motivo | texto | Compra, conteo físico, existencia inicial… |
| **usuario** | FK → usuarios | Quién registró el movimiento |

## Cómo se mantienen coherentes los datos

| Acción | Efecto automático |
|---|---|
| Crear repuesto con existencia inicial | Entrada en `kardex` («Existencia inicial») |
| Registra una entrada, salida o ajuste | Actualiza la existencia del repuesto y deja el movimiento en `kardex` (una salida falla si no hay existencia) |
| Cambia la «fecha del último mantenimiento» de un plan | El plan se **reinicia**: la próxima fecha se recalcula y su estado vuelve a Al día |
| Pasa el tiempo | El estado de cada plan (Vencido / Próximo / Al día) cambia solo, porque se calcula con la fecha de hoy |

## Migraciones

Cada app tiene su carpeta `migrations/`. `cuentas/migrations/0002_roles_iniciales.py` crea los 3 roles al migrar.
`mantenimiento/migrations/0005_quitar_servicios_e_historial.py` eliminó las tablas `servicios`, `servicio_repuestos` e `historial_equipo` (el módulo conserva solo el plan preventivo).
Tras cambiar un modelo: `python manage.py makemigrations` y `python manage.py migrate`.
