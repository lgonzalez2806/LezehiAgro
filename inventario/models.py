"""Tablas `inventario` (repuestos) y `kardex` (movimientos).

Relaciones:
- 1 repuesto -> muchos movimientos de kardex.

IMPORTANTE: la existencia de un repuesto NO se modifica a mano; se cambia solo
registrando movimientos con `inventario.services.registrar_movimiento()`.
"""
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse

class Repuesto(models.Model):
    class Unidad(models.TextChoices):
        UNIDAD = 'UND', 'Unidad'
        PIES = 'PIE', 'Pies'
        ONZAS = 'OZ', 'Onzas'

    # Se genera solo al crear (REP-0001, REP-0002...); no se escribe a mano.
    codigo = models.CharField('código interno', max_length=30, unique=True)
    nombre = models.CharField(max_length=150)
    descripcion = models.CharField('descripción', max_length=250, blank=True)
    unidad = models.CharField(max_length=3, choices=Unidad.choices, default=Unidad.PIES)
    existencia = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'),
                                     editable=False)
    costo = models.DecimalField('costo unitario', max_digits=10, decimal_places=2,
                                default=Decimal('0'), validators=[MinValueValidator(0)])
    precio_venta = models.DecimalField('precio de venta', max_digits=10, decimal_places=2,
                                       default=Decimal('0'), validators=[MinValueValidator(0)])
    stock_minimo = models.DecimalField('stock mínimo', max_digits=10, decimal_places=2,
                                       default=Decimal('0'), validators=[MinValueValidator(0)])
    ubicacion = models.CharField('ubicación en bodega', max_length=60, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'inventario'
        ordering = ['nombre']
        verbose_name = 'repuesto'
        verbose_name_plural = 'repuestos'

    def __str__(self):
        return f'{self.codigo} · {self.nombre}'

    def get_absolute_url(self):
        return reverse('inventario:detalle', args=[self.pk])

    def save(self, *args, **kwargs):     
        super().save(*args, **kwargs)

    @property
    def bajo_stock(self):
        return self.existencia <= self.stock_minimo

    @property
    def stock_texto(self):
        return 'Stock bajo' if self.bajo_stock else 'Normal'

    @property
    def stock_clase(self):
        return 'danger' if self.bajo_stock else 'success'

    @property
    def valor_total(self):
        """Valor de lo que hay en bodega, a costo."""
        return self.existencia * self.costo

    @property
    def margen(self):
        """Ganancia por unidad (precio de venta - costo)."""
        return self.precio_venta - self.costo


class Kardex(models.Model):
    class Tipo(models.TextChoices):
        ENTRADA = 'ENTRADA', 'Entrada'
        SALIDA = 'SALIDA', 'Salida'
        AJUSTE = 'AJUSTE', 'Ajuste'

    repuesto = models.ForeignKey(Repuesto, on_delete=models.PROTECT, related_name='movimientos')
    fecha = models.DateTimeField(auto_now_add=True)
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    cantidad = models.DecimalField(
        max_digits=10, decimal_places=2,
        help_text='Con signo: positiva si aumenta la existencia, negativa si la reduce.',
    )
    existencia_anterior = models.DecimalField(max_digits=10, decimal_places=2)
    existencia_posterior = models.DecimalField(max_digits=10, decimal_places=2)
    costo_unitario = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'))
    motivo = models.CharField(max_length=200, blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                null=True, related_name='movimientos_kardex')

    class Meta:
        db_table = 'kardex'
        ordering = ['-fecha', '-id']
        verbose_name = 'movimiento de kardex'
        verbose_name_plural = 'kardex'

    def __str__(self):
        return f'{self.get_tipo_display()} {self.cantidad} de {self.repuesto.codigo}'

    @property
    def tipo_clase(self):
        return {'ENTRADA': 'success', 'SALIDA': 'danger', 'AJUSTE': 'warning'}[self.tipo]
