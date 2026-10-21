# LeZehiAgro

Sistema web (Python + Django + SQLite) para el **mantenimiento de equipos agrícolas**: clientes y propietarios, identificación de equipos, plan preventivo por fecha, inventario de repuestos y kardex. Responsivo (móvil, tablet, escritorio) y listo para Visual Studio Code y GitHub.

## Módulos

Cada módulo tiene su guía de uso en `docs/`:

| Módulo | Qué hace | Guía |
|---|---|---|
| Cuentas | Login, usuarios, roles y control de acceso | [docs/modulo_cuentas.md](docs/modulo_cuentas.md) |
| Clientes y propietarios | Clientes, contacto y sus equipos | [docs/modulo_clientes.md](docs/modulo_clientes.md) |
| Identificación de equipos | Código automático, serie, marca y modelo en mayúsculas, año, tipo, estado | [docs/modulo_equipos.md](docs/modulo_equipos.md) |
| Mantenimiento | Plan preventivo por fecha | [docs/modulo_mantenimiento.md](docs/modulo_mantenimiento.md) |
| Inventario | Repuestos (costo y precio de venta), stock mínimo, kardex y carga masiva | [docs/modulo_inventario.md](docs/modulo_inventario.md) |
| Panel | Inicio con alertas | [docs/modulo_panel.md](docs/modulo_panel.md) |
| Base de datos | Las 7 tablas, campos y relaciones | [docs/base_de_datos.md](docs/base_de_datos.md) |
| **Guía completa del proyecto** | Cada carpeta y archivo explicado, para presentar el proyecto | [docs/guia_del_proyecto.md](docs/guia_del_proyecto.md) · [PDF](docs/guia_del_proyecto.pdf) |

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

**Datos de ejemplo (`seed_demo`):** crea los usuarios `admin_demo`, `tecnico_demo` y `supervisor_demo` (uno por rol), 3 clientes, 5 equipos, 7 repuestos y 4 planes de mantenimiento. La contraseña se **genera al azar y se muestra una sola vez** al terminar; si prefieres una propia: `python manage.py seed_demo --password TuClave`. Se puede ejecutar varias veces sin duplicar datos. Úsalo solo en desarrollo.

Pruebas automáticas (52): `python manage.py test`

> **Si tenías una base de datos anterior:** al introducir el usuario con rol hubo que empezar con una base nueva. La anterior quedó respaldada como `db.sqlite3.respaldo` (no se sube a GitHub). Vuelve a crear tu usuario con `createsuperuser`.

## 2. Acceso por roles (resumen)

| | Administrador | Técnico | Supervisor |
|---|---|---|---|
| Clientes / Equipos | todo | ver | todo |
| Mantenimiento / Inventario | todo | todo | ver |
| Usuarios | todo | — | — |

No hay registro público: el Administrador crea los usuarios en **Usuarios**. Detalle en [docs/modulo_cuentas.md](docs/modulo_cuentas.md). La matriz está en `cuentas/permisos.py`.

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
O desde VS Code: *Source Control → Publish to GitHub*. El `.gitignore` excluye `.venv/`, `db.sqlite3`, respaldos y `.env`. **Nunca subas contraseñas ni la `SECRET_KEY` real.**

## 4. Estructura del proyecto

Una carpeta `config/` de ajustes, **una app por módulo**, `templates/<app>/` y `static/`. Para una explicación detallada de cada carpeta y archivo, lee [docs/guia_del_proyecto.md](docs/guia_del_proyecto.md).

```
LeZehiAgro/
├── manage.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
├── db.sqlite3                 (se crea con migrate; no se sube a GitHub)
├── .vscode/                   settings.json · launch.json · extensions.json
├── docs/                      guia_del_proyecto (.md y .pdf) · guías por módulo · base_de_datos.md
├── datos/                     repuestos_iniciales.csv (carga masiva de repuestos)
├── config/                    asgi.py · settings.py · urls.py · wsgi.py
├── comun/                     forms.py · vistas.py · templatetags/ui.py   (utilidades compartidas)
├── cuentas/                   models · permisos · forms · views · urls · admin · tests
│   ├── context_processors.py
│   ├── management/commands/seed_demo.py
│   └── migrations/
├── clientes/                  models · forms · views · urls · admin
├── equipos/                   models · forms · views · urls · admin
├── mantenimiento/             models · services · forms · views · urls · admin · tests
├── inventario/                models · services · forms · views · urls · admin · tests
├── panel/                     views · urls · tests
├── templates/
│   ├── base.html · 403.html
│   ├── includes/              menu.html · paginacion.html
│   ├── comun/                 lista.html · formulario.html
│   ├── registration/          login.html
│   ├── cuentas/ · clientes/ · equipos/ · mantenimiento/ · inventario/ · panel/
└── static/                    css/estilos.css · js/app.js · img/ · vendor/ (librerías locales: tailwindcss/, README.md)
```
Cada app de negocio también contiene `__init__.py`, `apps.py` y `migrations/`, generados por Django.

## 5. Explicación de carpetas y archivos

### Raíz
| Elemento | Función |
|---|---|
| `manage.py` | Comandos de Django: `runserver`, `migrate`, `createsuperuser`, `test`, `seed_demo`, `importar_repuestos`. No se edita |
| `requirements.txt` | Paquetes necesarios (`pip install -r requirements.txt`) |
| `.gitignore` | Qué no sube Git: `.venv`, `db.sqlite3`, respaldos, `.env`, cachés, archivos temporales de Office |
| `.env.example` | Variables para producción: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` |
| `.venv/` | Entorno virtual de Python (no se sube) |

### `config/` — configuración global
| Archivo | Función |
|---|---|
| `settings.py` | Apps instaladas, SQLite, plantillas, estáticos, idioma español, zona horaria `America/Panama`, `AUTH_USER_MODEL = 'cuentas.Usuario'`, rutas de login y el procesador de contexto `perm` |
| `urls.py` | Rutas raíz: `admin/`, `cuentas/`, `clientes/`, `equipos/`, `mantenimiento/`, `inventario/` y `/` (panel) |
| `wsgi.py`, `asgi.py` | Puntos de entrada para servidores de producción |

### `comun/` — utilidades compartidas (sin modelos; está en INSTALLED_APPS solo para sus etiquetas de plantilla)
| Archivo | Función |
|---|---|
| `vistas.py` | `PermisoMixin` (control de acceso en servidor), `ListaBase` (listado con búsqueda, filtro y paginación), `CrearBase` / `EditarBase` (formularios). Cada módulo solo declara columnas, búsqueda y rutas |
| `forms.py` | `EstiloTailwindMixin`: aplica el estilo Tailwind a todos los campos de los formularios |
| `templatetags/ui.py` | Filtro `badge`: convierte el color de un estado (`success`, `warning`, `danger`…) en clases de Tailwind |

### Apps de negocio
Cada una sigue el recorrido **URL → vista → formulario → modelo → plantilla**.

| App | Archivos y función |
|---|---|
| `cuentas/` | `models.py` (Rol, Usuario) · `permisos.py` (matriz de permisos) · `context_processors.py` (variable `perm`) · `forms.py` · `views.py` · `urls.py` · `admin.py` · `management/commands/seed_demo.py` (datos de ejemplo) · `migrations/0002_roles_iniciales.py` (crea los 3 roles) · `tests.py` |
| `clientes/` | `models.py` (Cliente) · `forms.py` · `views.py` · `urls.py` · `admin.py` |
| `equipos/` | `models.py` (Equipo) · `forms.py` · `views.py` · `urls.py` · `admin.py` |
| `mantenimiento/` | `models.py` (PlanMantenimiento y su estado calculado) · `forms.py` · `views.py` · `urls.py` · `admin.py` · `tests.py` |
| `inventario/` | `models.py` (Repuesto con costo y precio de venta, Kardex) · `services.py` (`registrar_movimiento`, único punto que cambia la existencia) · `forms.py` · `views.py` · `urls.py` · `admin.py` · `management/commands/importar_repuestos.py` (carga masiva desde CSV) · `tests.py` |
| `panel/` | `views.py` (resumen de inicio) · `urls.py` · `tests.py` (prueba de humo de todas las pantallas) |

Archivos comunes de cada app: `__init__.py` (marca el paquete), `apps.py` (configuración de la app) y `migrations/` (historial de cambios de la base de datos).

### `templates/` — HTML
| Elemento | Función |
|---|---|
| `base.html` | Plantilla maestra: viewport responsivo, Tailwind CSS **en local** (`static/vendor/`), **componentes reutilizables** (`.btn`, `.tarjeta`, `.tabla`, `.badge`…), menú, mensajes y pie |
| `403.html` | Pantalla «Acceso denegado» |
| `includes/menu.html` | Menú responsivo; cada entrada se muestra solo si el rol tiene permiso |
| `includes/paginacion.html` | Paginación que conserva búsqueda y filtro |
| `comun/lista.html` | Listado genérico (búsqueda, filtro, tabla, paginación) |
| `comun/formulario.html` | Formulario genérico de alta/edición |
| `registration/login.html` | Pantalla de login (nombre de carpeta estándar de Django, como en la referencia) |
| `cuentas/`, `clientes/`, `equipos/`, `mantenimiento/`, `inventario/`, `panel/` | Pantallas propias de cada módulo (detalles, perfil, inicio…) |

### `static/`
| Archivo | Función |
|---|---|
| `css/estilos.css` | Color de fondo de la página (el resto del diseño es Tailwind) |
| `js/app.js` | Menú móvil (☰), menús desplegables y cierre de avisos, en JavaScript puro |
| `img/login-mantenimiento.webp` | Imagen de la pantalla de login (incluye el lema «Cuida tus equipos. Planifica. Produce.»). Para cambiarla, reemplaza el archivo manteniendo el nombre o edita `templates/registration/login.html` |
| `vendor/tailwindcss/tailwind-3.4.17.js` | Tailwind CSS 3.4.17 (licencia MIT), descargado de cdn.tailwindcss.com para funcionar sin Internet |
| `vendor/README.md` | Origen, versión y licencia de cada librería, y cómo actualizarla |

### `docs/`
Una guía `.md` por módulo y `base_de_datos.md` (tablas, campos, relaciones y diagrama).

## 6. Colores
Todo el diseño usa **Tailwind CSS** (archivo local en `static/vendor/tailwindcss/`, sin Internet, sin Node ni compilación). Se mantiene la paleta verde: `green-700` en barra, botones y encabezados de tarjeta; fondo `#f4f7f4` (`static/css/estilos.css`).

Dónde cambiar los colores:
| Qué | Dónde |
|---|---|
| Botones, tarjetas, tablas, enlaces, menú | Bloque `<style type="text/tailwindcss">` de `templates/base.html` (clases `.btn-primario`, `.tarjeta-titulo`, `.nav-link`…). Cambiar `green` por otro color de Tailwind (p. ej. `blue`, `emerald`) |
| Barra de navegación | `templates/includes/menu.html` (`bg-green-700`, `bg-green-800` = opción activa) |
| Campos de formulario | `comun/forms.py` (`CLASE_CAMPO`, `CLASE_CHECK`) |
| Colores de estados (distintivos) | `comun/templatetags/ui.py` (`COLORES`): verde = bien/operativo, amarillo = próximo/en proceso, rojo = vencido/stock bajo, gris = inactivo |
| Fondo de la página | `static/css/estilos.css` |

Los iconos son emojis (sin librería de iconos). Los menús desplegables y el botón ☰ del móvil usan `static/js/app.js`, sin dependencias.

## 7. Cómo ampliar el sistema

| Quiero… | Pasos |
|---|---|
| Agregar un campo | Editar `models.py` y el `forms.py` de la app → `makemigrations` → `migrate` |
| Agregar una pantalla al menú | Vista en `views.py` (hereda de `ListaBase`/`CrearBase` o `PermisoMixin`) → ruta en `urls.py` → enlace en `templates/includes/menu.html` dentro de `{% if perm.<modulo>.ver %}` |
| Crear un módulo nuevo | `python manage.py startapp nombre` → agregarlo a `INSTALLED_APPS` y a `config/urls.py` → declarar su permiso en `cuentas/permisos.py` |
| Cambiar quién puede qué | `cuentas/permisos.py` |

## 8. Paso a producción (resumen)
- Define `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False` y `DJANGO_ALLOWED_HOSTS`.
- `python manage.py collectstatic` y un servidor WSGI (gunicorn/waitress) detrás de HTTPS.
- Las librerías están en local (`static/vendor/`), así que no se necesita Internet en el navegador. Ese build de Tailwind genera los estilos en cada página: para un sitio público con mucho tráfico compila un CSS con el CLI de Tailwind (ver `static/vendor/README.md`). SQLite sirve para tráfico bajo; para más carga considera PostgreSQL.
