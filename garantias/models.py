"""Garantías de equipos. Tabla:

- `garantias`: periodo y condiciones de cobertura de un equipo.

Relación: 1 equipo -> muchas garantías (p. ej. de fábrica y una extendida).
La regla "¿esta reparación puede ir por garantía?" está en `garantias/services.py`.
"""
from datetime import date

from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse

from equipos.models import Equipo


class Garantia(models.Model):
    class Estado(models.TextChoices):
        VIGENTE = 'VIGENTE', 'Vigente'
        POR_INICIAR = 'POR_INICIAR', 'Por iniciar'
        VENCIDA = 'VENCIDA', 'Vencida'
        INACTIVA = 'INACTIVA', 'Inactiva'

    equipo = models.ForeignKey(Equipo, on_delete=models.PROTECT, related_name='garantias')
    referencia = models.CharField('referencia o documento', max_length=80, blank=True,
                                  help_text='Ej.: número de factura o de certificado de garantía')
    fecha_inicio = models.DateField('inicio de la garantía', default=date.today)
    fecha_fin = models.DateField('fin de la garantía')
    condiciones = models.TextField(
        'condiciones de la garantía',
        help_text='Qué cubre y qué no (partes, mano de obra, uso permitido...). Es obligatorio.')
    activa = models.BooleanField(default=True, help_text='Desmarca para anular la garantía.')
    fecha_registro = models.DateTimeField('fecha de registro', auto_now_add=True)

    class Meta:
        db_table = 'garantias'
        ordering = ['-fecha_fin', 'equipo__codigo_interno']
        verbose_name = 'garantía'
        verbose_name_plural = 'garantías'

    def __str__(self):
        referencia = f' · {self.referencia}' if self.referencia else ''
        return f'{self.equipo.codigo_interno}{referencia} (hasta {self.fecha_fin:%d/%m/%Y})'

    def get_absolute_url(self):
        return reverse('garantias:detalle', args=[self.pk])

    def clean(self):
        if self.fecha_inicio and self.fecha_fin and self.fecha_fin < self.fecha_inicio:
            raise ValidationError({'fecha_fin': 'La fecha final no puede ser anterior a la inicial.'})

    # ---- Estado calculado con la fecha de hoy (no se guarda) ----
    @property
    def estado(self):
        hoy = date.today()
        if not self.activa:
            return self.Estado.INACTIVA
        if hoy < self.fecha_inicio:
            return self.Estado.POR_INICIAR
        if hoy > self.fecha_fin:
            return self.Estado.VENCIDA
        return self.Estado.VIGENTE

    @property
    def estado_texto(self):
        return self.Estado(self.estado).label

    @property
    def estado_clase(self):
        return {'VIGENTE': 'success', 'POR_INICIAR': 'info', 'VENCIDA': 'danger',
                'INACTIVA': 'secondary'}[self.estado]
