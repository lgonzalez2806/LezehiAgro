"""Tabla `equipos`: cada equipo agrícola con su identificación y estado operativo.

Relación: pertenece a un cliente (1 cliente -> muchos equipos).
De un equipo cuelgan sus planes de mantenimiento preventivo (módulo mantenimiento).
"""
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse

from clientes.models import Cliente


class Equipo(models.Model):
    class Tipo(models.TextChoices):
        CORTACESPED = 'CORTACESPED', 'CORTACESPED'
        DESMALEZADORA = 'DESMALEZADORA', 'DESMALEZADORA'
        MOTOSIERRA = 'MOTOSIERRA', 'MOTOSIERRA'
        FUMIGADORA = 'FUMIGADORA', 'FUMIGADORA'
        PULVERIZADOR = 'PULVERIZADOR', 'PULVERIZADOR'
        AHOYADORA = 'AHOYADORA', 'AHOYADORA'
        TRACTOR = 'TRACTOR', 'TRACTOR'
        GENERADOR = 'GENERADOR', 'GENERADOR'
        MOTOBOMBA = 'MOTOBOMBA', 'MOTOBOMBA'
        BOMBA_MOCHILA = 'BOMBA_MOCHILA', 'BOMBA (MOCHILA)'
        CORTASETOS = 'CORTASETOS', 'CORTASETOS'
        HIDROLAVADORA = 'HIDROLAVADORA', 'HIDROLAVADORA'
        MONOCULTOR = 'MONOCULTOR', 'MONOCULTOR'
        PODADORA_DE_ALTURA = 'PODADORA_DE_ALTURA', 'PODADORA DE ALTURA'
        MOTOR_ESTACIONARIO = 'MOTOR_ESTACIONARIO', 'MOTOR ESTACIONARIO'
        TAMPER = 'TAMPER', 'TAMPER'
        TRONZADORA = 'TRONZADORA', 'TRONZADORA'

    class Estado(models.TextChoices):
        OPERATIVO = 'OPERATIVO', 'Operativo'
        EN_MANTENIMIENTO = 'EN_MANTENIMIENTO', 'En mantenimiento'
        FUERA_DE_SERVICIO = 'FUERA_DE_SERVICIO', 'Fuera de servicio'
        BAJA = 'BAJA', 'Dado de baja'

    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name='equipos',
                                verbose_name='cliente (propietario)')
    codigo_interno = models.CharField('código interno', max_length=30, unique=True)
    # Admite cualquier carácter; siempre se guarda en MAYÚSCULAS.
    numero_serie = models.CharField('número de serie', max_length=60, unique=True)
    tipo = models.CharField(max_length=20, choices=Tipo.choices, default=Tipo.TRACTOR)
    marca = models.CharField(max_length=60)
    modelo = models.CharField(max_length=60)
    anio = models.PositiveSmallIntegerField('año', validators=[MinValueValidator(1950)])
    estado = models.CharField('estado operativo', max_length=20, choices=Estado.choices,
                              default=Estado.OPERATIVO)
    observaciones = models.TextField(blank=True)
    fecha_registro = models.DateTimeField('fecha de registro', auto_now_add=True)

    class Meta:
        db_table = 'equipos'
        ordering = ['codigo_interno']
        verbose_name = 'equipo'
        verbose_name_plural = 'equipos'

    def __str__(self):
        return f'{self.codigo_interno} · {self.marca} {self.modelo}'

    def get_absolute_url(self):
        return reverse('equipos:detalle', args=[self.pk])

    def save(self, *args, **kwargs):
        # Serie, marca y modelo siempre en MAYÚSCULAS (al crear y al editar).
        self.numero_serie = self.numero_serie.strip().upper()
        self.marca = self.marca.strip().upper()
        self.modelo = self.modelo.strip().upper()       
        self.codigo_interno = self.codigo_interno.strip().upper() 
        super().save(*args, **kwargs)

    @property
    def estado_clase(self):
        """Color del distintivo (badge) según el estado."""
        return {
            self.Estado.OPERATIVO: 'success',
            self.Estado.EN_MANTENIMIENTO: 'warning',
            self.Estado.FUERA_DE_SERVICIO: 'danger',
            self.Estado.BAJA: 'secondary',
        }[self.estado]
