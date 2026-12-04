"""Tabla `clientes`: propietarios de los equipos agrícolas.

Relación: 1 cliente -> muchos equipos (ver equipos/models.py).
"""
from django.db import models
from django.urls import reverse


class Cliente(models.Model):
    class Tipo(models.TextChoices):
        NATURAL = 'NATURAL', 'Persona natural'
        JURIDICA = 'JURIDICA', 'Empresa'

    tipo = models.CharField('tipo de cliente', max_length=10, choices=Tipo.choices, default=Tipo.NATURAL)
    nombre = models.CharField('nombre o razón social', max_length=150)
    documento = models.CharField('cédula / RUC', max_length=30, unique=True)
    telefono = models.CharField('teléfono', max_length=30)
    correo = models.EmailField('correo electrónico', blank=True)
    direccion = models.CharField('dirección', max_length=250, blank=True)
    contacto = models.CharField('persona de contacto', max_length=100, blank=True)
    notas = models.TextField(blank=True)
    activo = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField('fecha de registro', auto_now_add=True)

    class Meta:
        db_table = 'clientes'
        ordering = ['nombre']
        verbose_name = 'cliente'
        verbose_name_plural = 'clientes'

    def __str__(self):
        return self.nombre

    def get_absolute_url(self):
        return reverse('clientes:detalle', args=[self.pk])

    @property
    def activo_texto(self):
        return 'Activo' if self.activo else 'Inactivo'

    @property
    def activo_clase(self):
        return 'success' if self.activo else 'secondary'
