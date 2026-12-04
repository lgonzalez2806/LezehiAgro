# LeZehiAgro

Sistema web (Python + Django + SQLite) para el **mantenimiento de equipos agrícolas**: clientes y propietarios, identificación de equipos, plan preventivo por fecha, órdenes de trabajo (técnicos, diagnóstico, repuestos, costeo, cotización y garantía), inventario de repuestos y kardex. Responsivo (móvil, tablet, escritorio) y listo para Visual Studio Code y GitHub.

## Módulos

Cada módulo tiene su guía de uso en `docs/`:

| Módulo | Qué hace | Guía |
|---|---|---|
| Cuentas | Login, usuarios, roles y control de acceso | [docs/modulo_cuentas.md](docs/modulo_cuentas.md) |
| Clientes y propietarios | Clientes, contacto y sus equipos | [docs/modulo_clientes.md](docs/modulo_clientes.md) |
| Identificación de equipos | Código manual, serie, marca y modelo en mayúsculas, año, tipo, estado | [docs/modulo_equipos.md](docs/modulo_equipos.md) |
| Mantenimiento | Plan preventivo por fecha | [docs/modulo_mantenimiento.md](docs/modulo_mantenimiento.md) |
| Órdenes de trabajo | Ciclo de la orden, técnicos sin choques de horario, diagnóstico y severidad, consumo de repuestos, costeo, cotización con aprobación, evidencias, cierre técnico y entrega | [docs/modulo_ordenes.md](docs/modulo_ordenes.md) |
| Garantías | Garantía por equipo y validación antes de reparar | [docs/modulo_garantias.md](docs/modulo_garantias.md) |
| Reportes | Métricas del taller: órdenes, tiempos, costos, técnicos, repuestos y CSV | [docs/modulo_reportes.md](docs/modulo_reportes.md) |
| Auditoría | Bitácora automática de quién hizo qué y trazabilidad por orden | [docs/modulo_auditoria.md](docs/modulo_auditoria.md) |
| Inventario | Repuestos (costo y precio de venta), stock mínimo, kardex y carga masiva | [docs/modulo_inventario.md](docs/modulo_inventario.md) |
| Panel | Inicio y alertas operativas (preventivos, stock, garantías y órdenes) | [docs/modulo_panel.md](docs/modulo_panel.md) |
| Base de datos | Las 7 tablas, campos y relaciones | [docs/base_de_datos.md](docs/base_de_datos.md) |

## 1. Puesta en marcha (Windows)

```powershell
# 1. Entorno virtual (ya existe en .venv; si lo borras, créalo así)
py -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Dependencias
pip install -r requirements.txt

# 3. Crear las tablas en SQLite (db.sqlite3) y los 3 roles base
python manage.py migrate

# 4. Tu usuario administrador (te pide usuario, correo y contraseña)
python manage.py createsuperuser

# 5. (Opcional) datos de ejemplo para probar
python manage.py seed_demo

# 6. Iniciar
python manage.py runserver
```

Abre <http://127.0.0.1:8000/> → te lleva al login.

**Datos de ejemplo (`seed_demo`):** crea los usuarios `admin_demo`, `tecnico_demo` y `supervisor_demo` (uno por rol), 3 clientes, 5 equipos, 7 repuestos, 4 planes de mantenimiento, 2 tarifas, 2 garantías y 4 órdenes de trabajo en distintos estados (una ya entregada). La contraseña se **genera al azar y se muestra una sola vez** al terminar; si prefieres una propia: `python manage.py seed_demo --password TuClave`. Se puede ejecutar varias veces sin duplicar datos. Úsalo solo en desarrollo.

Pruebas automáticas: `python manage.py test`

> **Si tenías una base de datos anterior:** al introducir el usuario con rol hubo que empezar con una base nueva. La anterior quedó respaldada como `db.sqlite3.respaldo` (no se sube a GitHub). Vuelve a crear tu usuario con `createsuperuser`.

## 2. Acceso por roles (resumen)

| | Administrador | Técnico | Supervisor |
|---|---|---|---|
| Clientes / Equipos | todo | ver | todo |
| Mantenimiento (plan) / Inventario | todo | todo | ver |
| Órdenes de trabajo | gestiona y opera | opera sus órdenes | gestiona |
| Garantías | todo | ver | todo |
| Tarifas | todo | — | — |
| Reportes y Auditoría | ver | — | ver |
| Usuarios | todo | — | — |

El Administrador crea los usuarios en **Usuarios**.

## 3. Visual Studio Code y GitHub

1. *File > Open Folder…* → esta carpeta. Acepta las extensiones recomendadas.
2. *Ctrl+Shift+P → Python: Select Interpreter* → `.venv` (ya configurado en `.vscode/settings.json`).
3. **F5** ejecuta y depura con «Django: runserver».

Subir a GitHub (crea antes un repositorio **vacío** en github.com):
```powershell
git branch -M main
git remote add origin https://github.com/TU_USUARIO/LeZehiAgro.git
git push -u origin main
```
O desde VS Code: *Source Control → Publish to GitHub*. El `.gitignore` excluye `.venv/`, `db.sqlite3`, respaldos, `.env` y `media/` (las evidencias subidas). **Nunca subas contraseñas ni la `SECRET_KEY` real.**

## 4. Estructura del proyecto

Una carpeta `config/` de ajustes, **una app por módulo**, `templates/<app>/` y `static/`. Para una explicación detallada de cada carpeta y archivo, lee [docs/guia_del_proyecto.md](docs/guia_del_proyecto.md).

```
LeZehiAgro/
├── manage.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
├── db.sqlite3                 
├── .vscode/                   settings.json · launch.json · extensions.json
├── config/                    asgi.py · settings.py · urls.py · wsgi.py
├── comun/                     forms.py · vistas.py · templatetags/ui.py   (utilidades compartidas)
├── cuentas/                   models · permisos · forms · views · urls · admin · tests
│   ├── context_processors.py
│   ├── management/commands/seed_demo.py
│   └── migrations/
├── clientes/                  models · forms · views · urls · admin
├── equipos/                   models · forms · views · urls · admin
├── mantenimiento/             models · forms · views · urls · admin · tests
├── ordenes/                   models · services · forms · views · urls · admin · tests
├── garantias/                 models · services · forms · views · urls · admin · tests
├── reportes/                  services · views · urls · tests
├── auditoria/                 models · middleware · senales · views · urls · admin · tests
├── inventario/                models · services · forms · views · urls · admin · tests
├── panel/                     views · urls · tests
├── templates/
│   ├── base.html · 403.html
│   ├── includes/              menu.html · paginacion.html
│   ├── comun/                 lista.html · formulario.html
│   ├── registration/          login.html
│   ├── cuentas/ · clientes/ · equipos/ · mantenimiento/ · ordenes/ · garantias/ · reportes/ · auditoria/ · inventario/ · panel/
└── static/                    css/estilos.css · js/app.js · img/ · vendor/ (librerías locales)
```