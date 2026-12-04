"""Auditoría: bitácora de todo lo que se hace en el sistema (tabla `auditoria`).

Cada fila dice QUIÉN hizo QUÉ, sobre QUÉ registro, CUÁNDO y desde QUÉ dirección IP.
Las filas se crean solas (ver `senales.py`) y nunca se editan ni se borran desde el sistema.
"""
from django.conf import settings
from django.db import models


class Registro(models.Model):
    class Accion(models.TextChoices):
        CREAR = 'CREAR', 'Creó'
        EDITAR = 'EDITAR', 'Modificó'
        ELIMINAR = 'ELIMINAR', 'Eliminó'
        ACCESO = 'ACCESO', 'Inició sesión'
        SALIDA = 'SALIDA', 'Cerró sesión'
        ACCESO_FALLIDO = 'ACCESO_FALLIDO', 'Intento de acceso fallido'

    fecha = models.DateTimeField(auto_now_add=True, db_index=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                blank=True, related_name='registros_auditoria')
    # Se guarda también el texto: si luego se borra o renombra al usuario, el rastro se conserva.
    usuario_texto = models.CharField('usuario', max_length=150, blank=True)
    accion = models.CharField(max_length=15, choices=Accion.choices, db_index=True)
    modelo = models.CharField('módulo', max_length=60, blank=True)
    objeto_id = models.CharField('id del registro', max_length=40, blank=True)
    objeto_texto = models.CharField('registro', max_length=200, blank=True)
    # Número de la orden, código del equipo o del repuesto: junta todo lo de un mismo trabajo.
    referencia = models.CharField(max_length=40, blank=True, db_index=True)
    # {"Campo": ["valor anterior", "valor nuevo"]}
    cambios = models.JSONField(default=dict, blank=True)
    ip = models.GenericIPAddressField('dirección IP', null=True, blank=True)

    class Meta:
        db_table = 'auditoria'
        ordering = ['-fecha', '-id']
        verbose_name = 'registro de auditoría'
        verbose_name_plural = 'registros de auditoría'

    def __str__(self):
        return f'{self.fecha:%d/%m/%Y %H:%M} · {self.usuario_texto or "sistema"} · {self.get_accion_display()} {self.modelo}'

    @property
    def accion_clase(self):
        return {'CREAR': 'success', 'EDITAR': 'info', 'ELIMINAR': 'danger', 'ACCESO': 'secondary',
                'SALIDA': 'secondary', 'ACCESO_FALLIDO': 'warning'}[self.accion]

    @property
    def lista_cambios(self):
        """Los cambios como filas para la plantilla: campo, antes, después."""
        return [{'campo': campo, 'antes': par[0], 'despues': par[1]}
                for campo, par in self.cambios.items()]
