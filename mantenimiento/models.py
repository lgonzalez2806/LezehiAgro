"""Mantenimiento preventivo de equipos. Tabla:

- `plan_mantenimiento`: cuándo toca el mantenimiento preventivo de un equipo (por fecha).

Relación: 1 equipo -> muchos planes.
"""
from datetime import date, timedelta

from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse

from equipos.models import Equipo


class PlanMantenimiento(models.Model):
    """Plan preventivo de un equipo: se repite cada N días desde el último mantenimiento."""

    class Estado(models.TextChoices):
        VENCIDO = 'VENCIDO', 'Vencido'
        PROXIMO = 'PROXIMO', 'Próximo'
        AL_DIA = 'AL_DIA', 'Al día'
        INACTIVO = 'INACTIVO', 'Inactivo'

    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, related_name='planes')
    servicio = models.CharField('servicio a realizar',max_length=100, help_text='Ej.: Cambio de aceite y filtros')
    descripcion = models.TextField('descripción', blank=True)
    intervalo_dias = models.PositiveIntegerField('se repite cada (días)',
                                                 validators=[MinValueValidator(1)])
    ultima_fecha = models.DateField('último mantenimiento (fecha)', default=date.today)
    aviso_dias = models.PositiveIntegerField('avisar con (días)', default=15)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'plan_mantenimiento'
        ordering = ['equipo__codigo_interno', 'servicio']
        verbose_name = 'plan de mantenimiento'
        verbose_name_plural = 'planes de mantenimiento'

    def __str__(self):
        return f'{self.equipo.codigo_interno} · {self.servicio}'

    def get_absolute_url(self):
        return reverse('mantenimiento:plan_lista')

    # ---- Cálculo de la próxima fecha y del estado ----
    @property
    def proxima_fecha(self):
        return self.ultima_fecha + timedelta(days=self.intervalo_dias)

    @property
    def dias_restantes(self):
        return (self.proxima_fecha - date.today()).days

    @property
    def estado(self):
        """VENCIDO si ya pasó la fecha; PRÓXIMO si faltan `aviso_dias` días o menos."""
        if not self.activo:
            return self.Estado.INACTIVO
        if self.dias_restantes < 0:
            return self.Estado.VENCIDO
        if self.dias_restantes <= self.aviso_dias:
            return self.Estado.PROXIMO
        return self.Estado.AL_DIA

    @property
    def estado_texto(self):
        return self.Estado(self.estado).label

    @property
    def estado_clase(self):
        return {'VENCIDO': 'danger', 'PROXIMO': 'warning', 'AL_DIA': 'success',
                'INACTIVO': 'secondary'}[self.estado]

    @property
    def proximo_texto(self):
        """Texto legible de cuándo toca: '12/11/2026'."""
        return self.proxima_fecha.strftime('%d/%m/%Y')
