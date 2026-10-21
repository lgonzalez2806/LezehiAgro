# Guía del proyecto LeZehiAgro

**Programación 5 · UTP** — Explicación completa de cada carpeta y archivo: qué es, qué hace, dónde se usa y qué concepto de programación enseña.

> Cómo leer esta guía: si tienes poco tiempo lee las secciones **1, 3 y 4** (qué es, cómo funciona y el mapa del proyecto). Si vas a **presentarlo**, lee además la **10** (guion de demostración) y la **11** (preguntas que puede hacer el profesor). La **5** es la referencia detallada archivo por archivo.

## Índice

1. [Qué es el proyecto](#1-qué-es-el-proyecto)
2. [Conceptos de programación que demuestra](#2-conceptos-de-programación-que-demuestra)
3. [Cómo funciona: el recorrido de una petición](#3-cómo-funciona-el-recorrido-de-una-petición)
4. [Mapa del proyecto](#4-mapa-del-proyecto)
5. [Carpeta por carpeta, archivo por archivo](#5-carpeta-por-carpeta-archivo-por-archivo)
6. [La base de datos](#6-la-base-de-datos)
7. [Seguridad y control de acceso](#7-seguridad-y-control-de-acceso)
8. [Las reglas de negocio más importantes (con código)](#8-las-reglas-de-negocio-más-importantes-con-código)
9. [Pruebas automáticas](#9-pruebas-automáticas)
10. [Cómo ejecutarlo y guion de demostración](#10-cómo-ejecutarlo-y-guion-de-demostración)
11. [Preguntas que puede hacer el profesor](#11-preguntas-que-puede-hacer-el-profesor)
12. [Glosario](#12-glosario)

---

## 1. Qué es el proyecto

**LeZehiAgro** es una aplicación web para un **taller de mantenimiento de equipos agrícolas** (tractores, motosierras, motobombas, cortacéspedes, etc.). Reemplaza el papel y las hojas de Excel por un sistema donde:

- se registran los **clientes** (propietarios) y sus **equipos**;
- se programa el **mantenimiento preventivo** de cada equipo (cada cierto número de días) y el sistema **avisa** cuándo toca;
- se controla el **inventario de repuestos** con un **kardex** (historial de entradas, salidas y ajustes);
- cada persona entra con **usuario y contraseña** y solo ve y hace lo que su **rol** permite.

### Los tres roles

| Rol | Qué puede hacer |
|---|---|
| **Administrador** | Todo, incluida la gestión de usuarios |
| **Técnico** | Registrar planes de mantenimiento y movimientos de inventario; solo consulta clientes y equipos |
| **Supervisor** | Registrar clientes y equipos; solo consulta el resto |

### Tecnologías usadas

| Tecnología | Para qué se usa | Dónde se ve |
|---|---|---|
| **Python 3.13** | Lenguaje de todo el código del servidor | Todos los `.py` |
| **Django 6.1** | *Framework* web: rutas, vistas, formularios, ORM, administración, seguridad | `config/`, y todas las apps |
| **SQLite** | Base de datos (un solo archivo, no necesita instalar un servidor) | `db.sqlite3` |
| **Plantillas de Django (HTML)** | Generar las páginas con datos dinámicos | carpeta `templates/` |
| **Tailwind CSS 3.4** | Diseño visual y *responsivo* (se adapta a celular, tableta y PC) | `static/vendor/tailwindcss/`, clases en las plantillas |
| **JavaScript puro** | Menú del celular, menús desplegables y cierre de avisos | `static/js/app.js` |
| **Git** | Control de versiones (historial de cambios) | `.git/` |
| **Visual Studio Code** | Editor, con configuración lista para ejecutar y depurar | `.vscode/` |

### Cifras del proyecto

**7** paquetes de código (6 apps + 1 de utilidades) · **7** tablas propias · **3** roles · **17** tipos de equipo · **52** pruebas automáticas · **15** plantillas HTML · **0** dependencias externas en el navegador (todo está en local, funciona sin Internet).

---

## 2. Conceptos de programación que demuestra

Esta tabla sirve para decirle al profesor *qué materia se aplicó y dónde verlo*.

| Concepto | Qué significa (en simple) | Dónde verlo en el proyecto |
|---|---|---|
| **Programación orientada a objetos** | Todo se modela con clases (un `Cliente` es una clase; cada cliente real es un objeto) | `*/models.py` |
| **Herencia** | Una clase reutiliza otra y la amplía | `Usuario(AbstractUser)` en `cuentas/models.py`; `ListaBase(PermisoMixin, ListView)` en `comun/vistas.py` |
| **Herencia múltiple / mixins** | Clases pequeñas que aportan *un* comportamiento y se combinan | `PermisoMixin` (control de acceso), `EstiloTailwindMixin` (estilo de formularios) |
| **Encapsulamiento** | Ocultar los detalles detrás de métodos o propiedades | `@property` en los modelos (`PlanMantenimiento.estado`, `Repuesto.margen`) |
| **Decoradores** | Funciones que modifican a otras | `@login_required`, `@transaction.atomic`, `@register.filter`, `@property` |
| **Manejo de excepciones** | Reaccionar a errores previstos | `StockInsuficiente` en `inventario/services.py` |
| **ORM** | Usar objetos Python en vez de escribir SQL | `Repuesto.objects.filter(...)` en cualquier vista |
| **Relaciones entre tablas** | Uno a muchos, uno a uno, tabla puente | `ForeignKey`, `OneToOneField` en los modelos |
| **Migraciones** | Versionar los cambios de la estructura de la base de datos | carpetas `*/migrations/` |
| **Transacciones** | O se guarda todo o no se guarda nada | `registrar_movimiento` con `@transaction.atomic` |
| **Patrón MVT** | Separar datos (Model), lógica (View) y presentación (Template) | todo el proyecto (sección 3) |
| **Capa de servicios** | Lógica de negocio fuera de las vistas | `inventario/services.py` |
| **DRY** (*no te repitas*) | Escribir una vez y reutilizar | `ListaBase`, `CrearBase`, `comun/lista.html`, `comun/formulario.html` |
| **Validación de datos** | No aceptar datos incorrectos | `clean()` y `clean_<campo>()` en los formularios y modelos |
| **Autenticación y autorización** | Quién eres / qué puedes hacer | `cuentas/` (sección 7) |
| **Seguridad web** | Contraseñas cifradas, token CSRF, escape automático (XSS) | `settings.py`, `{% csrf_token %}` en cada formulario |
| **Pruebas unitarias** | Código que comprueba que el código funciona | archivos `tests.py` (sección 9) |
| **Comandos propios** | Ampliar `manage.py` con tareas propias | `seed_demo`, `importar_repuestos` |
| **Documentación** | Código y proyecto explicados | comentarios en el código, `README.md`, `docs/` |

---

## 3. Cómo funciona: el recorrido de una petición

Django usa el patrón **MVT** (Modelo–Vista–Plantilla), parecido al conocido MVC:

| MVT (Django) | MVC clásico | Qué hace | Archivo |
|---|---|---|---|
| **Model** (Modelo) | Model | Define los datos y las reglas; habla con la base de datos | `models.py` |
| **View** (Vista) | Controller | Recibe la petición, decide qué hacer y devuelve una respuesta | `views.py` |
| **Template** (Plantilla) | View | El HTML que ve el usuario | `templates/…` |

Además hay dos piezas que conectan todo: **`urls.py`** (qué dirección va a qué vista) y **`forms.py`** (leer y validar los datos que el usuario escribe).

### El camino completo

```
 Navegador                                                                  Navegador
    │  1. el usuario abre /clientes/nuevo/                                      ▲
    ▼                                                                           │
 config/urls.py ──► clientes/urls.py ──► clientes/views.py (ClienteCrear)       │
   (¿qué app?)        (¿qué vista?)        2. ¿tiene sesión y permiso?          │
                                              (comun/vistas.py: PermisoMixin)   │
                                           3. crea el formulario                │
                                              (clientes/forms.py)               │
                                           4. si el usuario envió datos:        │
                                              valida ─► guarda con el modelo ───┤
                                              (clientes/models.py ─► SQLite)    │
                                           5. dibuja la página ─────────────────┘
                                              (templates/comun/formulario.html
                                               que extiende templates/base.html)
```

### Ejemplo paso a paso: «Un supervisor crea un cliente»

| Paso | Qué ocurre | Archivo donde pasa |
|---|---|---|
| 1 | El usuario pulsa «Nuevo cliente» y el navegador pide `/clientes/nuevo/` | `templates/comun/lista.html` (el botón) |
| 2 | Django busca la ruta: `clientes/` lleva a la app clientes y `nuevo/` a la vista `ClienteCrear` | `config/urls.py` → `clientes/urls.py` |
| 3 | **Antes de hacer nada** se comprueba que haya sesión iniciada y que su rol tenga permiso para *gestionar* clientes. Si no: redirige al login o muestra «Acceso denegado» | `comun/vistas.py` (`PermisoMixin`) y `cuentas/permisos.py` |
| 4 | Se crea un formulario vacío con los campos del cliente y estilo Tailwind | `clientes/forms.py` + `comun/forms.py` |
| 5 | Se dibuja la página con el formulario | `templates/comun/formulario.html` (extiende `templates/base.html`) |
| 6 | El usuario llena los datos y pulsa **Guardar**: el navegador envía los datos (más el token de seguridad CSRF) | el `<form method="post">` con `{% csrf_token %}` |
| 7 | La vista valida los datos: ¿el documento ya existe? ¿el teléfono está vacío? Si hay errores, vuelve a mostrar el formulario con los mensajes | `clientes/forms.py` y `clientes/models.py` |
| 8 | Si todo está bien, el modelo **guarda la fila** en la tabla `clientes` de SQLite | `clientes/models.py` → `db.sqlite3` |
| 9 | Se guarda un mensaje «Cliente registrado correctamente» y se **redirige** a la ficha del nuevo cliente (`get_absolute_url`) | `clientes/models.py`, `templates/base.html` (muestra el mensaje) |
| 10 | La ficha lee el cliente y sus equipos y los muestra | `clientes/views.py` (`ClienteDetalle`) + `templates/clientes/detalle.html` |

> **Idea clave para explicar:** el 80 % de las pantallas del sistema siguen este mismo recorrido gracias a las clases genéricas de `comun/vistas.py`. Cada módulo solo declara *qué* muestra (columnas, campos de búsqueda, rutas) y no repite *cómo* se hace.

---

## 4. Mapa del proyecto

```
lezehiagro/
├── manage.py                    ← comandos de Django
├── requirements.txt             ← librerías necesarias
├── README.md                    ← manual general
├── .gitignore · .env.example    ← Git y variables de entorno
├── db.sqlite3                   ← la base de datos
├── .vscode/                     ← configuración de Visual Studio Code
├── docs/                        ← documentación (esta guía y las guías por módulo)
├── datos/                       ← archivos de datos (CSV de repuestos)
│
├── config/                      ← CONFIGURACIÓN del proyecto (settings, rutas principales)
├── comun/                       ← UTILIDADES compartidas por todas las apps
│
├── cuentas/                     ← APP: usuarios, roles, login, permisos
├── clientes/                    ← APP: clientes y propietarios
├── equipos/                     ← APP: equipos
├── mantenimiento/               ← APP: plan de mantenimiento preventivo
├── inventario/                  ← APP: repuestos y kardex
├── panel/                       ← APP: pantalla de inicio
│
├── templates/                   ← HTML (todas las páginas)
└── static/                      ← CSS, JavaScript, imágenes, librerías
```

### Carpeta → qué es → para qué se usa (resumen rápido)

| Carpeta / archivo | Qué es | Para qué se usa |
|---|---|---|
| `config/` | El «cerebro de configuración» | Ajustes globales y la tabla de direcciones principal |
| `comun/` | Caja de herramientas | Evitar repetir código entre módulos |
| `cuentas/` | App de seguridad | Entrar al sistema y decidir quién puede qué |
| `clientes/` | App de negocio | Datos de los propietarios |
| `equipos/` | App de negocio | Datos de cada equipo |
| `mantenimiento/` | App de negocio | Lo que se le hace a los equipos y cuándo toca |
| `inventario/` | App de negocio | Repuestos y su historial de movimientos |
| `panel/` | App de presentación | Resumen y alertas al iniciar sesión |
| `templates/` | Plantillas HTML | Lo que ve el usuario |
| `static/` | Archivos estáticos | Diseño, scripts e imágenes |
| `docs/` | Documentación | Explicar el proyecto |
| `datos/` | Datos de entrada | Carga masiva de repuestos |
| `.vscode/` | Ajustes del editor | Ejecutar con F5, usar el intérprete correcto |

### ¿Qué es una «app» de Django?
Es un **paquete que agrupa un tema completo**: sus tablas (`models.py`), sus pantallas (`views.py`), sus direcciones (`urls.py`), sus formularios (`forms.py`), su administración (`admin.py`) y sus pruebas (`tests.py`). Así el proyecto está **modularizado**: si mañana se agrega «Facturación», se crea una app nueva sin tocar las demás.

---

## 5. Carpeta por carpeta, archivo por archivo

Formato de cada archivo: **qué es** · **qué hace** · **dónde se usa**.

### 5.1 La raíz del proyecto

| Archivo / carpeta | Qué es y qué hace | Dónde se usa |
|---|---|---|
| `manage.py` | Programa de línea de comandos de Django. Fija qué archivo de ajustes usar (`config.settings`) y ejecuta el comando que se le pida. **No se edita.** | Se usa desde la terminal: `python manage.py runserver` (iniciar), `migrate` (crear/actualizar tablas), `createsuperuser` (crear administrador), `test` (pruebas), `seed_demo` y `importar_repuestos` (comandos propios). VS Code lo usa al pulsar F5 (`.vscode/launch.json`) |
| `requirements.txt` | Lista de las librerías Python que necesita el proyecto. Solo contiene `Django>=6.1,<6.2` | `pip install -r requirements.txt` al preparar el entorno |
| `README.md` | Manual general: instalación, estructura, roles, cómo ampliar | Lo primero que lee quien abre el repositorio (GitHub lo muestra de portada) |
| `.gitignore` | Lista de lo que Git **no** debe subir: `.venv/`, `db.sqlite3`, `staticfiles/`, `.env`, cachés, respaldos, archivos temporales de Office | Git lo lee en cada `git add` |
| `.env.example` | Plantilla de las variables de entorno para producción (`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`). **No contiene secretos reales** | `config/settings.py` lee esas variables con `os.environ.get(...)` |
| `db.sqlite3` | **La base de datos.** Un solo archivo con todas las tablas y los datos. Se crea con `migrate` | `config/settings.py` (`DATABASES`) le dice a Django dónde está. **No se sube a GitHub** porque contiene usuarios |
| `db.sqlite3.respaldo` | Copia de seguridad de la base anterior, hecha antes de cambiar el modelo de usuario | Solo respaldo; el sistema no la usa |
| `.venv/` | **Entorno virtual:** Python y Django instalados solo para este proyecto, sin mezclar con otros | VS Code lo selecciona como intérprete (`.vscode/settings.json`). No se sube a Git |
| `staticfiles/` | Carpeta **generada** por `collectstatic` (copia todos los archivos estáticos juntos para producción) | No se usa en desarrollo; se ignora en Git |
| `.git/` | Repositorio de Git: guarda el historial de todos los cambios | Comandos `git` |

#### `.vscode/` — configuración de Visual Studio Code
| Archivo | Qué hace |
|---|---|
| `settings.json` | Usa el intérprete de `.venv`, activa el entorno en la terminal y trata los `.html` de `templates/` como plantillas Django (colores y ayudas correctas) |
| `launch.json` | Define la configuración «Django: runserver»: al pulsar **F5** se inicia el servidor con el depurador |
| `extensions.json` | Recomienda extensiones (Python, Debugpy, Django, GitHub) al abrir el proyecto |

---

### 5.2 `config/` — configuración del proyecto

Es la carpeta que **une todo**: no tiene tablas ni pantallas; solo ajustes y la tabla principal de direcciones.

| Archivo | Qué es y qué hace | Dónde se usa |
|---|---|---|
| `__init__.py` | Archivo vacío que le dice a Python «esta carpeta es un paquete importable» | Python, al hacer `import config` |
| `settings.py` | **Todos los ajustes** (explicados abajo) | Django lo carga al arrancar (lo indica `manage.py`) |
| `urls.py` | La **tabla de direcciones principal**: reparte cada prefijo a una app | Django consulta `ROOT_URLCONF = 'config.urls'` en cada petición |
| `wsgi.py` | Punto de entrada para servidores web tradicionales (gunicorn, waitress) | Solo en producción |
| `asgi.py` | Igual que `wsgi.py` pero para servidores asíncronos | Solo en producción |

#### Lo que contiene `settings.py`, sección por sección

| Sección | Qué configura | Por qué importa |
|---|---|---|
| `BASE_DIR` | La ruta de la carpeta del proyecto | Todas las demás rutas se arman a partir de aquí |
| `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` | Clave secreta, modo de depuración y dominios permitidos. Se leen de **variables de entorno** y tienen valores de desarrollo por defecto | Seguridad: en producción no se debe usar la clave de desarrollo ni `DEBUG=True` |
| `INSTALLED_APPS` | Lista de apps activas: las de Django (`admin`, `auth`, `sessions`, `messages`, `staticfiles`…) y las propias (`comun`, `cuentas`, `clientes`, `equipos`, `mantenimiento`, `inventario`, `panel`) | Si una app no está aquí, Django la ignora |
| `MIDDLEWARE` | «Filtros» por los que pasa **cada petición**: seguridad, sesiones, CSRF, autenticación, mensajes, protección contra *clickjacking* | Es lo que hace que `request.user` y los mensajes funcionen |
| `ROOT_URLCONF` | Archivo de rutas principal (`config.urls`) | Punto de partida para encontrar la vista |
| `TEMPLATES` | Dónde están las plantillas (`templates/`) y los **procesadores de contexto**, entre ellos el propio `cuentas.context_processors.permisos` que crea la variable `perm` | Hace que `{% if perm.clientes.gestionar %}` funcione en cualquier plantilla |
| `DATABASES` | SQLite, archivo `db.sqlite3` | Dónde se guardan los datos |
| `AUTH_PASSWORD_VALIDATORS` | Reglas para contraseñas (largo mínimo, no comunes, no solo números, no parecida al usuario) | Seguridad |
| `LANGUAGE_CODE = 'es'`, `TIME_ZONE = 'America/Panama'`, `USE_TZ` | Idioma español y hora de Panamá | Mensajes y fechas en español |
| `STATIC_URL`, `STATICFILES_DIRS`, `STATIC_ROOT` | Dónde están los archivos estáticos (`static/`) y a dónde se copian en producción (`staticfiles/`) | Que `{% static '...' %}` encuentre el CSS, JS e imágenes |
| `AUTH_USER_MODEL = 'cuentas.Usuario'` | Le dice a Django que use **nuestro** modelo de usuario (con rol) en vez del estándar | **Debe definirse antes de la primera migración**, por eso se hizo desde el inicio |
| `DEFAULT_AUTO_FIELD` | Tipo de la clave primaria automática (`BigAutoField`) | Todas las tablas tienen `id` numérico |
| `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL` | A dónde ir si falta sesión, después de entrar y después de salir | Flujo de acceso |

#### Tabla de direcciones principal (`config/urls.py`)

| Prefijo | Se reparte a | Contenido |
|---|---|---|
| `admin/` | Administración de Django | Panel técnico del programador |
| `cuentas/` | `cuentas/urls.py` | Login, perfil, usuarios |
| `clientes/` | `clientes/urls.py` | Clientes |
| `equipos/` | `equipos/urls.py` | Equipos |
| `mantenimiento/` | `mantenimiento/urls.py` | Plan de mantenimiento preventivo |
| `inventario/` | `inventario/urls.py` | Repuestos, kardex |
| *(vacío)* `/` | `panel/urls.py` | Pantalla de inicio |

---

### 5.3 `comun/` — utilidades compartidas

**No es una app de negocio** (no tiene tablas). Es una **caja de herramientas** que usan todos los módulos para no repetir código (principio DRY). Está registrada en `INSTALLED_APPS` solo para que Django encuentre sus etiquetas de plantilla.

| Archivo | Qué es y qué hace | Dónde se usa |
|---|---|---|
| `__init__.py` | Marca la carpeta como paquete | Python |
| `vistas.py` | **Vistas base reutilizables.** Contiene: **`PermisoMixin`** (exige sesión y permiso); **`ListaBase`** (listado con búsqueda `?q=`, filtro `?f=` y paginación); **`CrearBase`** y **`EditarBase`** (alta y edición con mensaje de éxito); y `_valor()` (ayuda que lee un dato de un objeto para llenar la tabla) | Todas las vistas de los módulos heredan de aquí: `ClienteLista(ListaBase)`, `EquipoCrear(CrearBase)`, `RepuestoEditar(EditarBase)`, etc. |
| `forms.py` | **`EstiloTailwindMixin`:** aplica el estilo visual a *todos* los campos de un formulario automáticamente. Define las clases `CLASE_CAMPO` y `CLASE_CHECK`. También `widget_fecha()` (selector de fecha del navegador) | Todos los formularios del proyecto (`ClienteForm`, `EquipoForm`, `PlanForm`…) lo heredan |
| `codigos.py` | `siguiente_codigo(modelo, campo, prefijo)`: calcula el próximo código libre (`EQ-0001`, `REP-0094`…) tomando el mayor número usado y sumando 1 | `Equipo.save()` y `Repuesto.save()` al crear |
| `templatetags/__init__.py` | Marca la carpeta de etiquetas de plantilla | Django la detecta al arrancar |
| `templatetags/ui.py` | Define el filtro **`badge`**: convierte un nombre de color (`success`, `warning`, `danger`…) en clases de Tailwind para las etiquetas de estado | Plantillas: `{{ objeto.estado_clase\|badge }}` en listados y fichas |

---

### 5.4 `cuentas/` — usuarios, roles, login y permisos

La app de **seguridad**. Responde a dos preguntas: *¿quién eres?* (autenticación) y *¿qué puedes hacer?* (autorización).

| Archivo | Qué es y qué hace | Dónde se usa |
|---|---|---|
| `__init__.py` | Marca el paquete | Python |
| `apps.py` | Declara el nombre de la app (`CuentasConfig`) | `INSTALLED_APPS` |
| `models.py` | **`Rol`** (tabla `roles`: código, nombre, descripción, activo) y **`Usuario`** (tabla `usuarios`: hereda de `AbstractUser` de Django y le añade `email` único, `telefono` y `rol`). Propiedades: `nombre_completo`, `es_admin`, `activo_texto`; método `puede(modulo, accion)`. En `save()`, un superusuario recibe automáticamente el rol Administrador | `AUTH_USER_MODEL` en `settings.py`; usado en todo el proyecto (`request.user`, `tecnico`, `creado_por`…) |
| `permisos.py` | **La matriz de permisos**: define los 3 roles y qué módulos puede *ver* y *gestionar* cada uno. Contiene la función `tiene_permiso(usuario, modulo, accion)`. **Es la única fuente de verdad**: para cambiar quién puede qué, solo se edita este archivo | `comun/vistas.py` (`PermisoMixin`), `context_processors.py`, `models.py` |
| `context_processors.py` | Crea la variable **`perm`** disponible en *todas* las plantillas (`perm.clientes.gestionar` → `True/False`) | Registrado en `TEMPLATES` de `settings.py`; usado en `includes/menu.html` y en los botones de las plantillas |
| `forms.py` | `LoginForm` (login con estilo y textos en español), `PerfilForm` (el usuario edita sus datos), `CambiarClaveForm` (cambiar su contraseña), `UsuarioCrearForm` y `UsuarioEditarForm` (el administrador crea/edita usuarios), `RestablecerClaveForm` (el administrador asigna contraseña nueva) | `cuentas/views.py` y `cuentas/urls.py` |
| `views.py` | `perfil` (ver/editar datos propios), `CambiarClaveView`, `UsuarioLista`, `UsuarioCrear`, `UsuarioEditar` y `usuario_restablecer_clave` (administración de usuarios, **solo para el Administrador**) | `cuentas/urls.py` |
| `urls.py` | Direcciones de la app (tabla abajo) | `config/urls.py` (`include('cuentas.urls')`) |
| `admin.py` | Registra `Rol` y `Usuario` en el administrador de Django, con los campos propios | `http://127.0.0.1:8000/admin/` |
| `tests.py` | 10 pruebas: login correcto/incorrecto, logout, acceso protegido y matriz de permisos por rol | `python manage.py test` |
| `management/commands/seed_demo.py` | **Comando propio** que carga datos de ejemplo (3 usuarios, clientes, equipos, repuestos y planes de mantenimiento). Se puede ejecutar varias veces sin duplicar (idempotente). La contraseña se genera al azar y se muestra una vez | `python manage.py seed_demo` |
| `management/__init__.py`, `management/commands/__init__.py` | Marcan las carpetas como paquetes (Django exige esta estructura para encontrar comandos propios) | Django |
| `migrations/0001_initial.py` | Crea las tablas `roles` y `usuarios` | `python manage.py migrate` |
| `migrations/0002_roles_iniciales.py` | **Migración de datos:** crea los 3 roles al migrar, para poder crear usuarios desde el primer momento | `migrate` |
| `migrations/0003_recepcionista_a_supervisor.py` | **Migración de datos:** el rol «Recepcionista» pasó a llamarse «Supervisor» (mismos permisos); convierte el rol y los usuarios que ya lo tenían | `migrate` |

**URLs de `cuentas/`**

| Dirección | Vista | Quién | Qué hace |
|---|---|---|---|
| `/cuentas/iniciar-sesion/` | `LoginView` de Django | Todos | Login |
| `/cuentas/cerrar-sesion/` | `LogoutView` | Con sesión | Cerrar sesión (solo por POST, seguro) |
| `/cuentas/perfil/` | `perfil` | Con sesión | Editar mis datos |
| `/cuentas/perfil/clave/` | `CambiarClaveView` | Con sesión | Cambiar mi contraseña |
| `/cuentas/usuarios/` | `UsuarioLista` | Administrador | Lista de usuarios |
| `/cuentas/usuarios/nuevo/` | `UsuarioCrear` | Administrador | Crear usuario |
| `/cuentas/usuarios/<id>/editar/` | `UsuarioEditar` | Administrador | Editar usuario, rol y estado |
| `/cuentas/usuarios/<id>/clave/` | `usuario_restablecer_clave` | Administrador | Asignar contraseña nueva |

> **Decisión de diseño:** no hay registro público. Es un sistema interno; los usuarios los crea el Administrador.

---

### 5.5 `clientes/` — clientes y propietarios

Tabla `clientes`. **Relación:** 1 cliente → muchos equipos.

| Archivo | Qué es y qué hace | Dónde se usa |
|---|---|---|
| `models.py` | Modelo **`Cliente`**: tipo (persona natural / empresa), nombre, documento (cédula/RUC, **único**), teléfono, correo, dirección, contacto, notas, activo, fecha de registro. Incluye `get_absolute_url()` (dirección de su ficha) y propiedades para mostrar el estado | Importado por `equipos/models.py` (FK `Equipo.cliente`), `clientes/views.py`, formularios |
| `forms.py` | `ClienteForm`: define qué campos se piden (hereda `EstiloTailwindMixin`) | `ClienteCrear` y `ClienteEditar` |
| `views.py` | `ClienteLista` (listado con búsqueda), `ClienteDetalle` (ficha con **equipos del propietario**), `ClienteCrear`, `ClienteEditar` | `clientes/urls.py` |
| `urls.py` | `''` lista · `nuevo/` crear · `<id>/` ficha · `<id>/editar/` editar | `config/urls.py` |
| `admin.py` | Registra Cliente en el administrador, con búsqueda y filtros | `/admin/` |
| `apps.py` | Nombre de la app | `INSTALLED_APPS` |
| `tests.py` | Vacío (los clientes se prueban de forma indirecta en `panel/tests.py`) | — |
| `migrations/0001_initial.py` | Crea la tabla `clientes` | `migrate` |

Plantilla propia: `templates/clientes/detalle.html` (la ficha). El listado y el formulario usan las plantillas genéricas de `comun/`.

---

### 5.6 `equipos/` — identificación de equipos

Tabla `equipos`. **Relación:** pertenece a un cliente; de un equipo cuelgan sus planes de mantenimiento.

| Archivo | Qué es y qué hace | Dónde se usa |
|---|---|---|
| `models.py` | Modelo **`Equipo`**: cliente, **código interno (automático `EQ-0001`)**, número de serie (único, **mayúsculas**), **tipo** (lista de 17), marca y modelo (**mayúsculas**), año, estado (Operativo / En mantenimiento / Fuera de servicio / Dado de baja), observaciones. Su `save()` convierte serie/marca/modelo a mayúsculas y genera el código si falta | `mantenimiento/models.py` (FK desde `PlanMantenimiento.equipo`), formularios y vistas |
| `forms.py` | `EquipoForm`: no pide el código (es automático); `clean_numero_serie`, `clean_marca` y `clean_modelo` pasan a mayúsculas **antes** de validar que la serie no esté repetida; el selector de clientes solo muestra clientes activos | `EquipoCrear` y `EquipoEditar` |
| `views.py` | `EquipoLista` (búsqueda y filtro por estado), `EquipoDetalle` (ficha con plan preventivo), `EquipoCrear` (acepta `?cliente=<id>` para preseleccionar al propietario y muestra el código asignado), `EquipoEditar` | `equipos/urls.py` |
| `urls.py` | `''`, `nuevo/`, `<id>/`, `<id>/editar/` | `config/urls.py` |
| `admin.py` | Registra Equipo (código solo lectura) | `/admin/` |
| `tests.py` | 11 pruebas: código automático y consecutivo, serie/marca/modelo en mayúsculas, serie repetida sin importar mayúsculas, lista de tipos exacta | `test` |
| `migrations/` | Historial de cambios de la tabla `equipos`: `0001_initial` (creación), `0002_quitar_horas_de_motor`, `0003_alter_codigo_interno_alter_tipo` (código automático y nuevos tipos), `0004_normalizar_serie_y_tipo` (migración de datos: serie en mayúsculas), `0005_marca_y_modelo_en_mayusculas` (migración de datos) | `migrate` |

Plantilla propia: `templates/equipos/detalle.html`.

---

### 5.7 `mantenimiento/` — plan de mantenimiento preventivo

Una sola tabla: `plan_mantenimiento`. Antes el módulo incluía servicios e historial de equipos; se eliminaron (menú, base de datos y documentación) y solo quedó el plan preventivo.

| Archivo | Qué es y qué hace | Dónde se usa |
|---|---|---|
| `models.py` | **`PlanMantenimiento`** (tabla `plan_mantenimiento`): «cada N días desde el último mantenimiento». Calcula `proxima_fecha`, `dias_restantes` y `estado` (Vencido / Próximo / Al día / Inactivo) — **no se guarda, se calcula al momento** | Vistas, `forms.py`, `panel/views.py` (alertas) y la ficha del equipo |
| `forms.py` | `PlanForm` (el selector de equipos oculta los dados de baja) | `PlanCrear` y `PlanEditar` |
| `views.py` | `PlanLista` (búsqueda y botón «Editar» por plan), `PlanCrear` (acepta `?equipo=<id>`), `PlanEditar` | `mantenimiento/urls.py` |
| `urls.py` | `planes/`, `planes/nuevo/`, `planes/<id>/editar/` | `config/urls.py` |
| `admin.py` | Registra el plan en el administrador | `/admin/` |
| `tests.py` | 10 pruebas: estados del plan, reinicio al cambiar la fecha del último mantenimiento y comprobación de que ya no existen servicios ni historial | `test` |
| `migrations/` | `0001_initial`, `0002_quitar_horas_de_motor`, `0003_fecha_ingreso_y_borrador`, `0004_ayuda_plan_que_atiende` y **`0005_quitar_servicios_e_historial`** (elimina las tablas de servicios, repuestos de servicio e historial) | `migrate` |

Plantilla propia: `templates/mantenimiento/plan_lista.html`.

> **Cómo se «reinicia» un plan:** al hacer el mantenimiento se edita el plan y se cambia «Último mantenimiento (fecha)». La próxima fecha se recalcula sola y el plan vuelve a «Al día».

---

### 5.8 `inventario/` — repuestos y kardex

Dos tablas: `inventario` (repuestos) y `kardex` (movimientos).

| Archivo | Qué es y qué hace | Dónde se usa |
|---|---|---|
| `models.py` | **`Repuesto`**: código interno (automático `REP-0001`), nombre, unidad (Unidad / Pies / Onzas), existencia (no editable a mano), costo, **precio de venta**, stock mínimo, ubicación, activo; propiedades `bajo_stock`, `valor_total`, `margen`. **`Kardex`**: cada entrada, salida o ajuste, con existencia anterior y posterior, motivo y usuario | Vistas, `panel/views.py` (stock bajo), `importar_repuestos.py` |
| `services.py` | **`registrar_movimiento()`**: el **único punto del sistema que cambia la existencia**. Valida, calcula, crea el movimiento de kardex y actualiza el repuesto, todo en una transacción. Lanza `StockInsuficiente` si se intenta sacar más de lo que hay | `inventario/views.py`, `importar_repuestos.py`, `seed_demo.py` |
| `forms.py` | `RepuestoForm` (sin código; con *existencia inicial* solo al crear) y `MovimientoForm` (tipo, cantidad, costo opcional, motivo) | Vistas |
| `views.py` | `RepuestoLista` (búsqueda y filtro «solo stock bajo»), `RepuestoDetalle`, `RepuestoCrear`, `RepuestoEditar`, `MovimientoCrear`, `KardexLista` | `inventario/urls.py` |
| `urls.py` | `''`, `nuevo/`, `kardex/`, `<id>/`, `<id>/editar/`, `<id>/movimiento/` | `config/urls.py` |
| `admin.py` | Repuestos con existencia de solo lectura; **el kardex no se puede editar ni agregar** desde el admin (es un registro histórico) | `/admin/` |
| `management/commands/importar_repuestos.py` | **Comando propio** de carga masiva desde un CSV: crea los repuestos con existencia inicial, aplica la regla de precio (el mayor entre el precio de la lista y costo + 10 %), se puede repetir sin duplicar y tiene modo `--simular` | `python manage.py importar_repuestos` |
| `tests.py` | 17 pruebas: entradas, salidas, ajustes, stock insuficiente, códigos automáticos, unidades, importación | `test` |
| `migrations/` | `0001_initial`, `0002_initial` (relaciones del kardex), `0003_…codigo_unidad`, `0004_precio_venta_y_unidad` | `migrate` |

Plantillas propias: `templates/inventario/detalle.html` y `movimiento.html`.

---

### 5.9 `panel/` — pantalla de inicio

No tiene tablas propias: **solo lee** de las demás apps y las resume.

| Archivo | Qué es y qué hace | Dónde se usa |
|---|---|---|
| `views.py` | Vista `inicio`: cuenta clientes activos y equipos; calcula los **planes vencidos y próximos** (y cuántos son) y los **repuestos con stock bajo** | `panel/urls.py` |
| `urls.py` | Una sola ruta: `''` (la página principal) | `config/urls.py` |
| `models.py`, `admin.py` | Casi vacíos, con un comentario (generados por Django; esta app no tiene tablas) | — |
| `apps.py` | Nombre de la app | `INSTALLED_APPS` |
| `tests.py` | 4 pruebas de humo: se cargan los datos de ejemplo y se **abren todas las pantallas** para detectar errores; alta de cliente y equipo por formulario; creación de usuario | `test` |
| `migrations/__init__.py` | Carpeta vacía (no hay tablas que migrar) | — |

Plantilla propia: `templates/panel/inicio.html`.

---

### 5.10 `templates/` — todo el HTML

Django busca aquí las plantillas (configurado en `TEMPLATES` de `settings.py`). Una plantilla es un HTML con **etiquetas de Django** (`{% ... %}`) y **variables** (`{{ ... }}`) que se llenan con datos.

**Herencia de plantillas:** todas las páginas empiezan con `{% extends 'base.html' %}` y solo llenan el hueco `{% block content %}`. Así el menú, los estilos y los mensajes están escritos una sola vez.

| Archivo | Qué es y qué hace | La usa |
|---|---|---|
| `base.html` | **Plantilla maestra.** Define el esqueleto: `<meta viewport>` (hace la página responsiva), carga Tailwind **desde `static/`**, declara los **componentes de diseño** reutilizables (`.btn`, `.tarjeta`, `.tabla`, `.badge`, `.nav-link`…), incluye el menú si hay sesión, muestra los mensajes (éxito/error) y carga `app.js` | Todas las demás plantillas la extienden |
| `403.html` | Pantalla «Acceso denegado» | Django la muestra cuando una vista lanza `PermissionDenied` (usuario sin permiso) |
| `registration/login.html` | Pantalla de inicio de sesión con la imagen a un lado y el formulario al otro (la carpeta `registration/` es el nombre estándar de Django) | `LoginView` en `cuentas/urls.py` |
| `includes/menu.html` | **Menú de navegación** responsivo (botón ☰ en celular). Cada opción aparece **solo si el rol tiene permiso** (`{% if perm.clientes.ver %}`) | `base.html` |
| `includes/paginacion.html` | Botones «Anterior / Siguiente» que conservan la búsqueda y el filtro | `comun/lista.html` |
| `comun/lista.html` | **Listado genérico:** título, botón «Nuevo», buscador, filtro, tabla con distintivos de estado y paginación. Se llena con lo que declara cada `ListaBase` | `ClienteLista`, `EquipoLista`, `RepuestoLista`, `KardexLista`, `UsuarioLista` (y `PlanLista`, que la extiende) |
| `comun/formulario.html` | **Formulario genérico** (muestra campos, ayudas y errores) | Todas las vistas de crear/editar, el cambio de contraseña y «asignar contraseña» |
| `cuentas/perfil.html` | Formulario «Mi perfil» | `perfil` en `cuentas/views.py` |
| `cuentas/usuario_editar.html` | Extiende `comun/formulario.html` y agrega el botón «Asignar nueva contraseña» | `UsuarioEditar` |
| `clientes/detalle.html` | Ficha del cliente: contacto y sus equipos | `ClienteDetalle` |
| `equipos/detalle.html` | Ficha del equipo: identificación y plan preventivo | `EquipoDetalle` |
| `mantenimiento/plan_lista.html` | Extiende `comun/lista.html` y agrega el botón «Editar» de cada plan | `PlanLista` |
| `inventario/detalle.html` | Ficha del repuesto: existencia, costo, precio, ganancia y últimos movimientos | `RepuestoDetalle` |
| `inventario/movimiento.html` | Formulario para registrar entrada, salida o ajuste | `MovimientoCrear` |
| `panel/inicio.html` | Pantalla de inicio: indicadores y alertas | `inicio` en `panel/views.py` |

---

### 5.11 `static/` — archivos estáticos

«Estático» = archivos que **no cambian** según el usuario (diseño, scripts, imágenes). Django los entrega con `{% static '...' %}`.

| Archivo | Qué es y qué hace | Dónde se usa |
|---|---|---|
| `css/estilos.css` | Solo el color de fondo de la página (el resto del diseño es Tailwind) | `base.html` |
| `js/app.js` | JavaScript propio, sin librerías: abre/cierra el menú del celular, los menús desplegables (se cierran con clic fuera o con Esc) y los avisos | `base.html` (con `defer`) y `includes/menu.html` (atributos `data-menu-toggle`, `data-dropdown-toggle`) |
| `img/login-mantenimiento.webp` | Imagen de la pantalla de login (incluye el lema) | `registration/login.html` |
| `vendor/tailwindcss/tailwind-3.4.17.js` | La librería **Tailwind CSS** guardada **en local**, para que el sistema funcione sin Internet | `base.html` |
| `vendor/README.md` | Anota origen, versión y licencia (MIT) de las librerías de terceros y cómo actualizarlas | Documentación |

---

### 5.12 `docs/` — documentación

| Archivo | Contenido |
|---|---|
| `guia_del_proyecto.md` | **Esta guía** |
| `base_de_datos.md` | Las 7 tablas, sus campos, relaciones y diagrama |
| `modulo_cuentas.md` | Login, roles y permisos |
| `modulo_clientes.md` | Módulo de clientes |
| `modulo_equipos.md` | Módulo de equipos (código automático, mayúsculas, tipos) |
| `modulo_mantenimiento.md` | Plan de mantenimiento preventivo |
| `modulo_inventario.md` | Repuestos, kardex, precio y carga masiva |
| `modulo_panel.md` | Pantalla de inicio |

### 5.13 `datos/`

| Archivo | Qué es | Dónde se usa |
|---|---|---|
| `repuestos_iniciales.csv` | 94 repuestos (descripción, precio de venta, costo) | `python manage.py importar_repuestos` (lo lee `inventario/management/commands/importar_repuestos.py`) |

### 5.14 Carpetas que se generan solas (no se editan)

| Carpeta | Qué es |
|---|---|
| `__pycache__/` (dentro de cada paquete) | Código Python ya compilado; Python lo crea para arrancar más rápido |
| `.venv/` | Entorno virtual |
| `staticfiles/` | Resultado de `collectstatic` |

---

## 6. La base de datos

Motor: **SQLite**. Las tablas se crean a partir de los modelos con las **migraciones** (`makemigrations` genera el archivo, `migrate` lo aplica). **Nunca se crean tablas a mano.**

### Las 7 tablas

| Tabla | Modelo | Qué guarda | Relación principal |
|---|---|---|---|
| `roles` | `cuentas.Rol` | Tipos de usuario | 1 rol → muchos usuarios |
| `usuarios` | `cuentas.Usuario` | Personas que entran al sistema | Pertenece a un rol |
| `clientes` | `clientes.Cliente` | Propietarios | 1 cliente → muchos equipos |
| `equipos` | `equipos.Equipo` | Cada equipo | Pertenece a un cliente |
| `plan_mantenimiento` | `mantenimiento.PlanMantenimiento` | Cuándo toca el mantenimiento preventivo | Pertenece a un equipo |
| `inventario` | `inventario.Repuesto` | Repuestos, existencia, costo y precio | 1 repuesto → muchos movimientos |
| `kardex` | `inventario.Kardex` | Entradas, salidas y ajustes | Pertenece a un repuesto |

> Django agrega sus propias tablas (`django_session`, `django_migrations`, `auth_permission`, `django_admin_log`, etc.) para sesiones, historial de migraciones y administración. No se tocan.

### Diagrama de relaciones

```mermaid
erDiagram
    roles ||--o{ usuarios : "1 rol tiene muchos usuarios"
    clientes ||--o{ equipos : "1 cliente tiene muchos equipos"
    equipos ||--o{ plan_mantenimiento : "1 equipo tiene muchos planes"
    inventario ||--o{ kardex : "movimientos"
    usuarios ||--o{ kardex : "registró el movimiento"
```

Lectura: `A ||--o{ B` significa «una fila de A se relaciona con muchas de B».

### Conceptos de base de datos que se aplican

| Concepto | Dónde |
|---|---|
| **Clave primaria** (`id` automático) | Todas las tablas |
| **Clave foránea** (`ForeignKey`) | `Equipo.cliente`, `PlanMantenimiento.equipo`, `Kardex.repuesto`… |
| **Restricción de unicidad** | `documento`, `numero_serie`, `codigo_interno` |
| **Integridad referencial** (`on_delete=PROTECT`) | No se puede borrar un cliente con equipos, ni un repuesto con movimientos, ni un rol con usuarios |
| **Campos calculados (no guardados)** | `PlanMantenimiento.estado`, `Repuesto.margen` |
| **Tipo `Decimal` para dinero y cantidades** | `costo`, `precio_venta`, `existencia`: evita los errores de redondeo del `float` |

### Lo que el sistema hace solo (reglas automáticas)

| Si el usuario… | El sistema automáticamente… |
|---|---|
| Crea un equipo | Le asigna el código `EQ-0001`, `EQ-0002`… y pasa serie, marca y modelo a MAYÚSCULAS |
| Crea un repuesto con existencia inicial | Le asigna `REP-0001`… y registra una **entrada** en el kardex |
| Registra una entrada, salida o ajuste de inventario | Actualiza la existencia y deja el movimiento en el kardex (una salida falla si no hay existencia) |
| Cambia la «fecha del último mantenimiento» de un plan | El plan se **reinicia**: se recalcula la próxima fecha y vuelve a «Al día» |
| Pasan los días | El estado de cada plan (Vencido / Próximo / Al día) cambia solo, porque se calcula con la fecha de hoy |

---

## 7. Seguridad y control de acceso

### Autenticación (¿quién eres?)
- Usuario y contraseña en `/cuentas/iniciar-sesion/`.
- Las contraseñas se guardan **cifradas con hash (PBKDF2)**, nunca en texto plano.
- Los validadores de `settings.py` rechazan contraseñas débiles.
- Cerrar sesión es un **POST** con token (no se puede provocar con un simple enlace).

### Autorización (¿qué puedes hacer?) — en **tres capas**

| Capa | Dónde | Qué logra |
|---|---|---|
| 1. **Servidor (la que de verdad protege)** | `comun/vistas.py` → `PermisoMixin` | Si el rol no tiene permiso, el servidor responde 403 **aunque el usuario escriba la dirección a mano** |
| 2. **Menú** | `templates/includes/menu.html` con la variable `perm` | Cada rol solo ve sus opciones |
| 3. **Botones** | Plantillas con `{% if perm.clientes.gestionar %}` | Los botones de crear/editar solo aparecen si se puede |

> Ocultar un botón **no es seguridad** (se puede escribir la URL). Por eso la capa 1 es la importante y las otras dos son comodidad.

### Matriz de permisos (`cuentas/permisos.py`)

| Módulo | Administrador | Técnico | Supervisor |
|---|---|---|---|
| Clientes | ver + gestionar | ver | ver + gestionar |
| Equipos | ver + gestionar | ver | ver + gestionar |
| Mantenimiento (plan preventivo) | ver + gestionar | ver + gestionar | ver |
| Inventario (repuestos, kardex) | ver + gestionar | ver + gestionar | ver |
| Usuarios | ver + gestionar | — | — |

*Ver* = consultar · *Gestionar* = crear, editar y registrar movimientos. Un **superusuario** siempre tiene todo.

### Otras protecciones

| Amenaza | Defensa | Dónde |
|---|---|---|
| **CSRF** (enviar formularios en nombre del usuario) | Token en cada formulario | `{% csrf_token %}` en las plantillas + `CsrfViewMiddleware` |
| **Inyección SQL** | El ORM envía los datos como parámetros, no como texto SQL | Todas las consultas (`.filter(...)`) |
| **XSS** (meter código en un campo) | Las plantillas **escapan** automáticamente lo que muestran | Motor de plantillas de Django |
| **Secretos en el código** | La clave y el modo debug se leen de variables de entorno | `settings.py`, `.env.example` |
| **Borrar datos importantes** | `on_delete=PROTECT`; el kardex no se edita ni borra | Modelos y `inventario/admin.py` |

---

## 8. Las reglas de negocio más importantes (con código)

### 8.1 Permisos — `cuentas/permisos.py`
```python
def tiene_permiso(usuario, modulo, accion='ver'):
    if not usuario.is_authenticated or not usuario.is_active:
        return False
    if usuario.is_superuser:
        return True
    rol = getattr(usuario, 'rol', None)
    if rol is None or not rol.activo:
        return False
    return rol.codigo in PERMISOS.get(modulo, {}).get(accion, ())
```
Una sola función responde «¿puede este usuario hacer esto?». La usan las vistas, el menú y las plantillas, así que **las tres capas siempre coinciden**.

### 8.2 Control de acceso en las vistas — `comun/vistas.py`
```python
class PermisoMixin(AccessMixin):
    modulo = None          # p. ej. 'clientes'
    accion = 'ver'         # 'ver' o 'gestionar'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or not tiene_permiso(request.user, self.modulo, self.accion):
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)
```
`dispatch` se ejecuta **antes** que cualquier otro código de la vista. Sin sesión → login; con sesión pero sin permiso → 403.
Cada vista solo declara `modulo = 'clientes'` y listo.

### 8.3 Inventario — `inventario/services.py`
Toda variación de existencia pasa por **una sola función**:

| Tipo | Qué ingresa el usuario | Resultado |
|---|---|---|
| Entrada | Cantidad que entra | Suma |
| Salida | Cantidad que sale | Resta; **si no alcanza, lanza `StockInsuficiente`** |
| Ajuste | La existencia **real contada** | El sistema calcula la diferencia |

```python
nueva = anterior + variacion
if nueva < 0:
    raise StockInsuficiente(f'Existencia insuficiente de {repuesto.codigo}: ...')
```
Está decorada con `@transaction.atomic`: si algo falla a la mitad, **no queda nada a medias**. Cada movimiento guarda existencia anterior y posterior, así el kardex es **auditable**.

### 8.4 Estado del plan preventivo (calculado, no guardado) — versión simplificada
```python
@property
def estado(self):
    if not self.activo:                       return INACTIVO
    if self.dias_restantes < 0:               return VENCIDO
    if self.dias_restantes <= self.aviso_dias: return PROXIMO
    return AL_DIA
```
`proxima_fecha = ultima_fecha + intervalo_dias`. Como depende de «hoy», **si se guardara se desactualizaría**; por eso es una propiedad. Para «reiniciar» el plan basta editar `ultima_fecha`: la próxima fecha y el estado se recalculan solos.

### 8.5 Códigos automáticos — `comun/codigos.py`
`siguiente_codigo(Equipo, 'codigo_interno', 'EQ-')` toma el mayor número usado y suma 1 → `EQ-0001`, `EQ-0002`… Los usan `Equipo.save()` y `Repuesto.save()` cuando el código está vacío.

---

## 9. Pruebas automáticas

Una **prueba unitaria** es código que ejecuta una parte del sistema y comprueba que el resultado es el esperado. Sirven para **detectar errores al hacer cambios**: si algo se rompe, una prueba falla.

```powershell
python manage.py test        # ejecuta las 52 pruebas (usa una base de datos temporal, no toca la real)
```

| Archivo | Pruebas | Qué comprueban |
|---|---|---|
| `cuentas/tests.py` | 10 | Login correcto e incorrecto, logout, panel protegido, rol del superusuario, **matriz de permisos por rol**, menú oculto según rol |
| `equipos/tests.py` | 11 | Código automático y consecutivo, serie/marca/modelo en mayúsculas al crear y editar, serie repetida (sin importar mayúsculas), lista exacta de 17 tipos |
| `inventario/tests.py` | 17 | Entradas, salidas, ajustes, stock insuficiente, stock bajo, código automático, unidades, **importación masiva** (regla de precio, redondeo, repetible, simulación) |
| `mantenimiento/tests.py` | 10 | Estados del plan (vencido/próximo/al día), reinicio al cambiar la fecha, y que ya no existan servicios ni historial |
| `panel/tests.py` | 4 | Datos de ejemplo repetibles, **todas las pantallas abren**, alta de cliente y equipo, alta de usuario |

Cada clase hereda de `TestCase` de Django, que crea una base de datos vacía por cada prueba. Con `self.client` simula a un usuario navegando.

---

## 10. Cómo ejecutarlo y guion de demostración

### Preparar (una sola vez)
```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo          # datos de ejemplo; muestra una contraseña generada
python manage.py runserver          # abrir http://127.0.0.1:8000/
```
`seed_demo` crea tres usuarios, uno por rol: `admin_demo`, `tecnico_demo` y `supervisor_demo`. **Anota la contraseña que muestra al terminar** (solo la muestra una vez). Para elegirla tú: `python manage.py seed_demo --password TuClave`.

### Guion sugerido (10–12 minutos)

| Min | Qué mostrar | Qué explicar |
|---|---|---|
| 1 | Abrir `README.md` y el mapa de la sección 4 | Qué problema resuelve, tecnologías, 6 apps + `comun` |
| 2 | Login (imagen y formulario). Entrar como **admin_demo** | Autenticación, contraseñas cifradas, CSRF |
| 3 | **Inicio:** indicadores, planes vencidos, stock bajo | `panel/views.py`; el estado del plan se calcula, no se guarda |
| 4 | **Clientes → ficha** de un cliente | Relación 1 a muchos (los equipos de un propietario) |
| 5 | **Equipos → Nuevo:** escribir marca/modelo/serie en minúscula | **Código automático** y **mayúsculas**; serie repetida rechazada |
| 6 | **Mantenimiento:** ver los planes y sus estados; editar uno vencido cambiando la fecha del último mantenimiento | Estado calculado (Vencido / Próximo / Al día); el plan se reinicia al actualizar la fecha |
| 7 | **Inventario:** abrir un repuesto → *Registrar movimiento*; intentar una salida mayor a la existencia | `registrar_movimiento`, `StockInsuficiente`, transacción |
| 8 | **Inventario → Kardex** | Auditoría: existencia anterior/posterior, quién y por qué |
| 9 | **Inventario → Nuevo repuesto** (código `REP-…` automático) y la carga masiva `importar_repuestos --simular` | Código automático, comandos propios, idempotencia |
| 10 | Salir y entrar como **supervisor_demo**: no aparece *Usuarios*; escribir `/cuentas/usuarios/` en la barra | **403** aunque se escriba la URL: control de acceso en el servidor |
| 11 | Terminal: `python manage.py test` | 52 pruebas automáticas pasan |
| 12 | Mostrar `docs/` y el código de `comun/vistas.py` | DRY, mixins, documentación |

---

## 11. Preguntas que puede hacer el profesor

**¿Por qué Django y no solo Python con otra librería?**
Porque Django trae *incluido* lo que un sistema real necesita: ORM, rutas, formularios con validación, administración, autenticación, sesiones y protección CSRF/XSS. Se programa menos y con menos riesgo de errores de seguridad.

**¿Qué es el ORM y qué ventaja tiene?**
Es la capa que traduce clases Python a tablas y consultas SQL. Escribes `Equipo.objects.filter(estado='OPERATIVO')` y Django genera el SQL. Ventajas: menos código, no depende del motor de base de datos y protege contra inyección SQL.

**¿Por qué SQLite y no MySQL o PostgreSQL?**
Es un solo archivo, sin instalación: ideal para desarrollo y para un taller pequeño. Como se usa el ORM, **cambiar a PostgreSQL solo requiere modificar `DATABASES` en `settings.py`**.

**¿Qué son las migraciones?**
Archivos que describen cada cambio de la estructura de la base de datos (crear tabla, agregar o quitar campo). Permiten versionar la base como se versiona el código y actualizar una base con datos reales sin perderlos. Ejemplo: al quitar las horas de motor, cambiar el rol «Recepcionista» por «Supervisor» o eliminar los servicios, el resto de los datos se conservó.

**¿Por qué existe `services.py` si ya hay `views.py`?**
Las vistas se encargan de HTTP (recibir y responder). Las reglas del negocio (descontar inventario, no dejar existencia negativa) viven aparte para que **tengan un solo lugar**, se puedan probar sin navegador y las reutilicen varias partes (vistas, importación, datos de ejemplo).

**¿Cómo evitas que alguien entre a una página sin permiso escribiendo la dirección?**
`PermisoMixin` valida el permiso en el servidor antes de ejecutar la vista. Ocultar el botón es solo comodidad visual.

**¿Cómo se protegen las contraseñas?**
Django las guarda con PBKDF2 (un hash con sal). Nunca se almacenan ni se muestran en texto plano.

**¿Por qué usar `Decimal` y no `float` para costos y existencia?**
`float` comete errores de redondeo (0.1 + 0.2 ≠ 0.3). Con dinero y cantidades inventariadas eso no es aceptable.

**¿Por qué el estado del plan no se guarda en la base de datos?**
Depende de la fecha de hoy; un valor guardado quedaría desactualizado al día siguiente. Se calcula al consultarlo con una propiedad.

**¿Por qué el kardex no se puede editar ni borrar?**
Es un registro histórico: si se pudiera modificar, perdería su valor para auditar. Las correcciones se hacen con un **ajuste**, que deja constancia.

**¿Qué pasa si dos personas usan el inventario a la vez?**
`registrar_movimiento` usa una transacción y `select_for_update` (bloqueo de fila). Detalle honesto: **SQLite ignora ese bloqueo** (es de un solo escritor a la vez); en PostgreSQL funcionaría con bloqueo real.

**¿Qué limitaciones tiene el proyecto?** *(conviene decirlas, demuestran criterio)*
- Los códigos `EQ-0001`/`REP-0001` se calculan con «mayor + 1»; con muchos usuarios simultáneos convendría una secuencia en la base de datos.
- No hay recuperación de contraseña por correo (el administrador asigna una nueva).
- No hay API REST ni aplicación móvil (la web ya es responsiva).
- Tailwind en local genera los estilos en el navegador; en producción se recomienda compilar un CSS.
- Los precios y costos se redondean a 2 decimales.

**¿Cómo se podría ampliar?**
Facturación, reportes en PDF/Excel, notificaciones por correo de mantenimientos próximos, API REST con Django REST Framework, PostgreSQL y despliegue con gunicorn + HTTPS.

**¿Cómo se agrega un módulo nuevo?**
`python manage.py startapp nombre` → agregarlo a `INSTALLED_APPS` y a `config/urls.py` → declarar su permiso en `cuentas/permisos.py` → crear sus modelos, vistas (heredando de `ListaBase`/`CrearBase`), plantillas y pruebas.

---

## 12. Glosario

| Término | Significado sencillo |
|---|---|
| **Framework** | Conjunto de herramientas ya hechas sobre las que se construye una aplicación (Django) |
| **App** | Paquete de Django que agrupa un tema (clientes, equipos…) |
| **Modelo** | Clase que representa una tabla; cada objeto es una fila |
| **Vista** | Función o clase que recibe una petición y devuelve una respuesta |
| **Plantilla** | HTML con huecos que Django llena con datos |
| **URL / ruta** | Dirección que escribe el navegador; `urls.py` decide qué vista la atiende |
| **Formulario** | Clase que define los campos que se piden y cómo se validan |
| **Migración** | Archivo que describe un cambio en la estructura de la base de datos |
| **ORM** | Capa que convierte objetos Python en consultas SQL |
| **Mixin** | Clase pequeña que aporta un comportamiento y se mezcla con otras por herencia |
| **Middleware** | Filtro por el que pasa cada petición (seguridad, sesión, CSRF…) |
| **Sesión** | Forma en que el servidor recuerda que ya iniciaste sesión |
| **CSRF** | Ataque que intenta enviar acciones en tu nombre; se evita con un token en cada formulario |
| **XSS** | Ataque que mete código en una página; se evita escapando lo que se muestra |
| **Hash** | Transformación de una contraseña que no se puede revertir |
| **Rol** | Grupo de permisos asignado a un usuario |
| **Kardex** | Registro de entradas, salidas y ajustes de un inventario |
| **Existencia** | Cantidad de un repuesto disponible ahora |
| **Stock mínimo** | Cantidad por debajo de la cual hay que reponer |
| **Idempotente** | Que se puede ejecutar varias veces sin duplicar el resultado (`seed_demo`, `importar_repuestos`) |
| **Transacción** | Grupo de operaciones que se guardan todas o ninguna |
| **Tabla puente** | Tabla que une dos tablas en una relación muchos a muchos |
| **Entorno virtual** | Carpeta con Python y librerías aisladas para un solo proyecto |
| **Responsivo** | Diseño que se adapta al tamaño de la pantalla |
| **Estático** | Archivo que no cambia por usuario (CSS, JS, imágenes) |
