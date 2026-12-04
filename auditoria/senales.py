"""Señales que llenan la bitácora automáticamente.

Se auditan todos los modelos de los módulos operativos (`APPS_AUDITADAS`): al crear, modificar
o eliminar un registro se guarda quién, cuándo y qué valores cambiaron. También el inicio y cierre
de sesión y los intentos de acceso fallidos.

Límites (documentados en docs/modulo_auditoria.md):
- Las operaciones masivas de Django (`queryset.update()`, `bulk_create()`) no disparan señales.
- Nunca se guardan contraseñas (`CAMPOS_OCULTOS`).
"""
from datetime import date, datetime
from decimal import Decimal

from django.apps import apps
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.db import models
from django.db.models.signals import post_delete, post_save, pre_save
from django.utils import timezone

from .middleware import peticion_actual
from .models import Registro

APPS_AUDITADAS = ('clientes', 'equipos', 'mantenimiento', 'inventario', 'garantias', 'ordenes', 'cuentas')
CAMPOS_OCULTOS = {'password', 'last_login'}
MAX_TEXTO = 1000


def modelos_auditados():
    return [m for m in apps.get_models()
            if m._meta.app_label in APPS_AUDITADAS and m is not Registro]


def _campos(modelo):
    return [c for c in modelo._meta.concrete_fields if c.name not in CAMPOS_OCULTOS]


def _valor(campo, valor):
    """Texto estable de un valor, igual venga de la base o del objeto (para comparar bien)."""
    if valor is None:
        return ''
    if isinstance(campo, models.DecimalField):
        return f'{Decimal(valor):.{campo.decimal_places}f}'
    if isinstance(valor, datetime):
        if timezone.is_aware(valor):
            valor = timezone.localtime(valor)
        return valor.strftime('%d/%m/%Y %H:%M:%S')
    if isinstance(valor, date):
        return valor.strftime('%d/%m/%Y')
    if isinstance(valor, bool):
        return 'Sí' if valor else 'No'
    return str(valor)[:MAX_TEXTO]


def _referencia(instancia):
    for atributo in ('referencia_auditoria', 'codigo_interno', 'codigo'):
        valor = getattr(instancia, atributo, None)
        if valor:
            return str(valor)[:40]
    try:  # movimientos de kardex: el código del repuesto
        return str(instancia.repuesto.codigo)[:40]
    except AttributeError:
        return ''


def _datos_peticion():
    request = peticion_actual.get()
    if request is None:
        return None, ''
    usuario = getattr(request, 'user', None)
    if usuario is not None and not usuario.is_authenticated:
        usuario = None
    # REMOTE_ADDR: la cabecera X-Forwarded-For la puede falsificar el cliente.
    return usuario, request.META.get('REMOTE_ADDR') or None


def _guardar(accion, instancia, cambios):
    usuario, ip = _datos_peticion()
    try:
        texto = str(instancia)[:200]
    except Exception:  # un __str__ que depende de datos ya borrados
        texto = f'{instancia._meta.verbose_name} #{instancia.pk}'
    Registro.objects.create(
        usuario=usuario, usuario_texto=usuario.get_username() if usuario else 'sistema',
        accion=accion, modelo=str(instancia._meta.verbose_name).capitalize(),
        objeto_id=str(instancia.pk), objeto_texto=texto, referencia=_referencia(instancia),
        cambios=cambios, ip=ip)


# ---------------------------------------------------------------- cambios en los datos
def antes_de_guardar(sender, instance, raw=False, **kwargs):
    instance._auditoria_antes = None
    if raw or not instance.pk:
        return
    nombres = [c.attname for c in _campos(sender)]
    instance._auditoria_antes = sender._default_manager.filter(pk=instance.pk).values(*nombres).first()


def despues_de_guardar(sender, instance, created, raw=False, **kwargs):
    if raw:
        return
    antes = getattr(instance, '_auditoria_antes', None)
    instance._auditoria_antes = None
    cambios = {}
    if created or antes is None:
        for campo in _campos(sender):
            nuevo = _valor(campo, getattr(instance, campo.attname))
            if nuevo != '':
                cambios[str(campo.verbose_name).capitalize()] = ['', nuevo]
        _guardar(Registro.Accion.CREAR, instance, cambios)
        return
    for campo in _campos(sender):
        anterior = _valor(campo, antes[campo.attname])
        nuevo = _valor(campo, getattr(instance, campo.attname))
        if anterior != nuevo:
            cambios[str(campo.verbose_name).capitalize()] = [anterior, nuevo]
    if cambios:  # un guardado sin cambios no deja rastro
        _guardar(Registro.Accion.EDITAR, instance, cambios)


def despues_de_borrar(sender, instance, **kwargs):
    cambios = {}
    for campo in _campos(sender):
        valor = _valor(campo, getattr(instance, campo.attname, None))
        if valor != '':
            cambios[str(campo.verbose_name).capitalize()] = [valor, '']
    _guardar(Registro.Accion.ELIMINAR, instance, cambios)


# ---------------------------------------------------------------- accesos
def _acceso(accion, usuario, texto, request):
    ip = request.META.get('REMOTE_ADDR') if request is not None else None
    Registro.objects.create(
        usuario=usuario if usuario is not None and usuario.pk else None, usuario_texto=texto[:150],
        accion=accion, modelo='Usuario', objeto_id=str(usuario.pk) if usuario is not None and usuario.pk else '',
        objeto_texto=texto[:200], ip=ip or None)


def al_iniciar_sesion(sender, request, user, **kwargs):
    _acceso(Registro.Accion.ACCESO, user, user.get_username(), request)


def al_cerrar_sesion(sender, request, user, **kwargs):
    if user is not None:
        _acceso(Registro.Accion.SALIDA, user, user.get_username(), request)


def al_fallar_acceso(sender, credentials, request=None, **kwargs):
    # Solo el nombre de usuario que se intentó: la contraseña NUNCA se guarda.
    _acceso(Registro.Accion.ACCESO_FALLIDO, None, str(credentials.get('username', ''))[:150], request)


def conectar():
    for modelo in modelos_auditados():
        clave = modelo._meta.label_lower
        pre_save.connect(antes_de_guardar, sender=modelo, dispatch_uid=f'aud_pre_{clave}')
        post_save.connect(despues_de_guardar, sender=modelo, dispatch_uid=f'aud_post_{clave}')
        post_delete.connect(despues_de_borrar, sender=modelo, dispatch_uid=f'aud_del_{clave}')
    user_logged_in.connect(al_iniciar_sesion, dispatch_uid='aud_login')
    user_logged_out.connect(al_cerrar_sesion, dispatch_uid='aud_logout')
    user_login_failed.connect(al_fallar_acceso, dispatch_uid='aud_login_fail')
