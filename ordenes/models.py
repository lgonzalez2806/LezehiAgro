"""Órdenes de trabajo. Tablas:

- `ordenes_trabajo`     : la orden (ciclo de estados, diagnóstico, garantía)
- `orden_cambios_estado`: historial de cada cambio de estado
- `orden_asignaciones`  : técnicos asignados a la orden
- `orden_cotizaciones`  : cotización y aprobación del cliente
- `orden_consumos`      : repuestos usados (descuentan el kardex)
- `orden_mano_obra`     : horas trabajadas con la tarifa aplicada
- `orden_otros_cargos`  : otros cargos (transporte, insumos...)
- `tarifas`             : tarifas de mano de obra por hora
- `orden_evidencias`    : fotos y PDF de la orden (antes, durante, después)
- `orden_cierres_tecnicos`: trabajo realizado y resultado de las pruebas finales
- `orden_entregas`      : acta de entrega del equipo al cliente

Relación: 1 equipo -> muchas órdenes; 1 orden -> muchos técnicos, cotizaciones, consumos,
horas, cargos y evidencias; 1 orden -> un cierre técnico y una entrega. Las reglas (transiciones, conflictos de horario, consumo) están en `services.py`.
"""
import os
import re
import uuid
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from equipos.models import Equipo
from garantias.models import Garantia
from inventario.models import Kardex, Repuesto

from .validadores import EXTENSIONES_IMAGEN, validar_archivo_evidencia

CENTAVO = Decimal('0.01')


def _dinero(valor):
    return Decimal(valor).quantize(CENTAVO)


class Tarifa(models.Model):
    """Tarifa de mano de obra por hora. Al registrar horas se COPIA su valor (ver ManoObra)."""

    nombre = models.CharField(max_length=80, unique=True, help_text='Ej.: Técnico general')
    valor_hora = models.DecimalField('valor por hora', max_digits=10, decimal_places=2,
                                     validators=[MinValueValidator(0)])
    activa = models.BooleanField(default=True)

    class Meta:
        db_table = 'tarifas'
        ordering = ['nombre']
        verbose_name = 'tarifa de mano de obra'
        verbose_name_plural = 'tarifas de mano de obra'

    def __str__(self):
        return f'{self.nombre} ({self.valor_hora}/h)'

    def get_absolute_url(self):
        return reverse('ordenes:tarifa_lista')

    @property
    def activa_texto(self):
        return 'Activa' if self.activa else 'Inactiva'

    @property
    def activa_clase(self):
        return 'success' if self.activa else 'secondary'


class OrdenTrabajo(models.Model):
    class Estado(models.TextChoices):
        BORRADOR = 'BORRADOR', 'Borrador'
        ASIGNADA = 'ASIGNADA', 'Asignada'
        EN_DIAGNOSTICO = 'EN_DIAGNOSTICO', 'En diagnóstico'
        ESPERANDO_APROBACION = 'ESPERANDO_APROBACION', 'Esperando aprobación'
        EN_REPARACION = 'EN_REPARACION', 'En reparación'
        EN_PRUEBA = 'EN_PRUEBA', 'En prueba'
        FINALIZADA = 'FINALIZADA', 'Finalizada'
        ENTREGADA = 'ENTREGADA', 'Entregada'
        CANCELADA = 'CANCELADA', 'Cancelada'

    class Cobertura(models.TextChoices):
        CLIENTE = 'CLIENTE', 'Cobra al cliente'
        GARANTIA = 'GARANTIA', 'Garantía'

    class Prioridad(models.TextChoices):
        BAJA = 'BAJA', 'Baja'
        MEDIA = 'MEDIA', 'Media'
        ALTA = 'ALTA', 'Alta'
        URGENTE = 'URGENTE', 'Urgente'

    class Severidad(models.TextChoices):
        LEVE = 'LEVE', 'Leve'
        MODERADA = 'MODERADA', 'Moderada'
        GRAVE = 'GRAVE', 'Grave'
        CRITICA = 'CRITICA', 'Crítica'

    class Condicion(models.TextChoices):  # cómo está el equipo ANTES de reparar
        FUNCIONA = 'FUNCIONA', 'Funciona con normalidad'
        CON_FALLAS = 'CON_FALLAS', 'Funciona con fallas'
        INMOVILIZADO = 'INMOVILIZADO', 'No funciona'
        RIESGO = 'RIESGO', 'Riesgo de seguridad: no debe operarse'

    # Estados en los que se considera que el técnico tiene el horario ocupado.
    OCUPAN_HORARIO = (Estado.ASIGNADA, Estado.EN_DIAGNOSTICO, Estado.ESPERANDO_APROBACION,
                      Estado.EN_REPARACION, Estado.EN_PRUEBA)
    CERRADAS = (Estado.FINALIZADA, Estado.ENTREGADA, Estado.CANCELADA)
    ABIERTAS = (Estado.BORRADOR, *OCUPAN_HORARIO)

    # Se genera solo al crear (OT-0001, OT-0002...).
    numero = models.CharField('número de orden', max_length=20, unique=True, editable=False,
                              blank=True)
    equipo = models.ForeignKey(Equipo, on_delete=models.PROTECT, related_name='ordenes')
    estado = models.CharField(max_length=25, choices=Estado.choices, default=Estado.BORRADOR,
                              editable=False)
    fecha_ingreso = models.DateField('fecha de ingreso del equipo', default=date.today)
    inicio_programado = models.DateTimeField('inicio programado')
    fin_programado = models.DateTimeField('fin programado')

    # diagnóstico y severidad
    falla_reportada = models.TextField('falla reportada por el cliente')
    diagnostico = models.TextField('diagnóstico técnico', blank=True)
    causa_probable = models.TextField('causa probable', blank=True)
    prioridad = models.CharField(max_length=10, choices=Prioridad.choices, default=Prioridad.MEDIA)
    severidad = models.CharField(max_length=10, choices=Severidad.choices, blank=True)
    condicion_equipo = models.CharField('condición del equipo antes de reparar', max_length=15,
                                        choices=Condicion.choices, blank=True)

    # quién paga
    tipo_cobertura = models.CharField('cobertura', max_length=10, choices=Cobertura.choices,
                                      default=Cobertura.CLIENTE)
    garantia = models.ForeignKey(Garantia, on_delete=models.PROTECT, null=True, blank=True,
                                 related_name='ordenes')
    garantia_condiciones_ok = models.BooleanField(
        'confirmo que la falla cumple las condiciones de la garantía', default=False)
    garantia_validada_en = models.DateTimeField(null=True, blank=True, editable=False)

    observaciones = models.TextField(blank=True)
    creada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                   editable=False, related_name='ordenes_creadas')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_finalizacion = models.DateTimeField(null=True, blank=True, editable=False)
    fecha_entrega = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        db_table = 'ordenes_trabajo'
        ordering = ['-fecha_creacion', '-id']
        verbose_name = 'orden de trabajo'
        verbose_name_plural = 'órdenes de trabajo'

    def __str__(self):
        return f'{self.numero} · {self.equipo.codigo_interno}'

    def get_absolute_url(self):
        return reverse('ordenes:detalle', args=[self.pk])

    def save(self, *args, **kwargs):
        if not self.numero:
            self.numero = self._siguiente_numero()
        super().save(*args, **kwargs)

    @staticmethod
    def _siguiente_numero():
        """OT-0001, OT-0002... toma el mayor número usado y suma 1."""
        usados = [int(m.group(1)) for n in OrdenTrabajo.objects.values_list('numero', flat=True)
                  if (m := re.fullmatch(r'OT-(\d+)', n))]
        return f'OT-{max(usados, default=0) + 1:04d}'

    # ---- Presentación ----
    @property
    def estado_clase(self):
        return {'BORRADOR': 'secondary', 'ASIGNADA': 'info', 'EN_DIAGNOSTICO': 'info',
                'ESPERANDO_APROBACION': 'warning', 'EN_REPARACION': 'warning',
                'EN_PRUEBA': 'info', 'FINALIZADA': 'success', 'ENTREGADA': 'success',
                'CANCELADA': 'danger'}[self.estado]

    @property
    def prioridad_clase(self):
        return {'BAJA': 'secondary', 'MEDIA': 'info', 'ALTA': 'warning',
                'URGENTE': 'danger'}[self.prioridad]

    @property
    def severidad_clase(self):
        return {'LEVE': 'success', 'MODERADA': 'warning', 'GRAVE': 'danger', 'CRITICA': 'danger',
                '': 'secondary'}[self.severidad]

    @property
    def cobertura_clase(self):
        return 'success' if self.tipo_cobertura == self.Cobertura.GARANTIA else 'secondary'

    @property
    def programada_texto(self):
        return f'{timezone.localtime(self.inicio_programado):%d/%m/%Y %H:%M}'

    # ---- Reglas de estado ----
    @property
    def abierta(self):
        return self.estado in self.ABIERTAS

    @property
    def editable(self):
        """Se puede editar mientras no esté finalizada, entregada o cancelada."""
        return self.estado not in self.CERRADAS

    @property
    def admite_costos(self):
        """Consumos, horas y cargos solo mientras se trabaja en el equipo."""
        return self.estado in (self.Estado.EN_DIAGNOSTICO, self.Estado.EN_REPARACION,
                               self.Estado.EN_PRUEBA)

    @property
    def admite_evidencias(self):
        """Se pueden subir y quitar evidencias hasta que el equipo se entrega o la orden se cancela."""
        return self.estado not in (self.Estado.ENTREGADA, self.Estado.CANCELADA)

    @property
    def es_garantia(self):
        return self.tipo_cobertura == self.Cobertura.GARANTIA

    @property
    def referencia_auditoria(self):
        return self.numero

    # ---- cierre técnico y entrega ----
    @property
    def cierre(self):
        return getattr(self, 'cierre_tecnico', None)

    @property
    def cierre_listo(self):
        """El cierre técnico existe y la prueba final fue satisfactoria."""
        return self.cierre is not None and self.cierre.pruebas_ok

    @property
    def acta_entrega(self):
        return getattr(self, 'entrega', None)

    # ---- diagnóstico ----
    @property
    def faltantes_diagnostico(self):
        pendientes = []
        if not self.diagnostico.strip():
            pendientes.append('diagnóstico técnico')
        if not self.causa_probable.strip():
            pendientes.append('causa probable')
        if not self.severidad:
            pendientes.append('severidad')
        if not self.condicion_equipo:
            pendientes.append('condición del equipo')
        return pendientes

    @property
    def diagnostico_completo(self):
        return not self.faltantes_diagnostico

    # ---- cotización ----
    @property
    def cotizacion_pendiente(self):
        return next((c for c in self.cotizaciones.all() if c.estado == Cotizacion.Estado.PENDIENTE), None)

    @property
    def cotizacion_aprobada(self):
        return next((c for c in self.cotizaciones.all() if c.estado == Cotizacion.Estado.APROBADA), None)

    # ---- costeo (usa los valores guardados en cada línea, no las tarifas actuales) ----
    @property
    def consumos_vigentes(self):
        return [c for c in self.consumos.all() if not c.devuelto]

    @property
    def costo_mano_obra(self):
        return _dinero(sum((m.subtotal for m in self.mano_obra.all()), Decimal('0')))

    @property
    def costo_repuestos(self):
        """Repuestos a precio de venta (lo que se cobra)."""
        return _dinero(sum((c.subtotal for c in self.consumos_vigentes), Decimal('0')))

    @property
    def costo_repuestos_interno(self):
        """Repuestos a costo de bodega (informativo, para ver el margen)."""
        return _dinero(sum((c.subtotal_costo for c in self.consumos_vigentes), Decimal('0')))

    @property
    def total_otros_cargos(self):
        return _dinero(sum((o.monto for o in self.otros_cargos.all()), Decimal('0')))

    @property
    def total_orden(self):
        return self.costo_mano_obra + self.costo_repuestos + self.total_otros_cargos

    @property
    def total_a_cobrar(self):
        """Una reparación en garantía no se le cobra al cliente."""
        return Decimal('0.00') if self.es_garantia else self.total_orden

    @property
    def excede_cotizacion(self):
        aprobada = self.cotizacion_aprobada
        return bool(aprobada) and self.total_orden > aprobada.total


class CambioEstado(models.Model):
    """Historial: cada vez que la orden cambia de estado."""

    orden = models.ForeignKey(OrdenTrabajo, on_delete=models.CASCADE, related_name='cambios')
    estado_anterior = models.CharField(max_length=25, choices=OrdenTrabajo.Estado.choices)
    estado_nuevo = models.CharField(max_length=25, choices=OrdenTrabajo.Estado.choices)
    fecha = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    nota = models.CharField(max_length=250, blank=True)

    class Meta:
        db_table = 'orden_cambios_estado'
        ordering = ['-fecha', '-id']
        verbose_name = 'cambio de estado'
        verbose_name_plural = 'cambios de estado'

    def __str__(self):
        return f'{self.orden.numero}: {self.estado_anterior} → {self.estado_nuevo}'

    @property
    def referencia_auditoria(self):
        return self.orden.numero


class Asignacion(models.Model):
    """Un técnico asignado a una orden. La orden puede tener varios."""

    orden = models.ForeignKey(OrdenTrabajo, on_delete=models.CASCADE, related_name='asignaciones')
    tecnico = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                related_name='asignaciones')
    fecha_asignacion = models.DateTimeField(auto_now_add=True)
    asignado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                     null=True, related_name='asignaciones_hechas')

    class Meta:
        db_table = 'orden_asignaciones'
        ordering = ['tecnico__first_name', 'tecnico__last_name']
        constraints = [models.UniqueConstraint(fields=['orden', 'tecnico'], name='tecnico_unico_por_orden')]
        verbose_name = 'asignación de técnico'
        verbose_name_plural = 'asignaciones de técnicos'

    def __str__(self):
        return f'{self.orden.numero} · {self.tecnico}'

    @property
    def referencia_auditoria(self):
        return self.orden.numero


class Cotizacion(models.Model):
    """Cotización de una reparación NO cubierta; el cliente debe aprobarla."""

    class Estado(models.TextChoices):
        PENDIENTE = 'PENDIENTE', 'Pendiente de respuesta'
        APROBADA = 'APROBADA', 'Aprobada'
        RECHAZADA = 'RECHAZADA', 'Rechazada'

    orden = models.ForeignKey(OrdenTrabajo, on_delete=models.CASCADE, related_name='cotizaciones')
    detalle = models.TextField('trabajos que se cotizan')
    mano_obra = models.DecimalField('mano de obra estimada', max_digits=10, decimal_places=2,
                                    default=Decimal('0'), validators=[MinValueValidator(0)])
    repuestos = models.DecimalField('repuestos estimados', max_digits=10, decimal_places=2,
                                    default=Decimal('0'), validators=[MinValueValidator(0)])
    otros_cargos = models.DecimalField('otros cargos estimados', max_digits=10, decimal_places=2,
                                       default=Decimal('0'), validators=[MinValueValidator(0)])
    vigencia_dias = models.PositiveIntegerField('válida por (días)', default=15,
                                                validators=[MinValueValidator(1)])
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDIENTE,
                              editable=False)
    fecha_emision = models.DateTimeField(auto_now_add=True)
    creada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                   editable=False, related_name='cotizaciones_creadas')
    # Respuesta del cliente
    respondida_en = models.DateTimeField(null=True, blank=True, editable=False)
    respondida_por = models.CharField('cliente que responde', max_length=120, blank=True)
    respuesta_nota = models.CharField('observación de la respuesta', max_length=250, blank=True)

    class Meta:
        db_table = 'orden_cotizaciones'
        ordering = ['-fecha_emision', '-id']
        verbose_name = 'cotización'
        verbose_name_plural = 'cotizaciones'

    def __str__(self):
        return f'{self.numero_texto} · {self.orden.numero}'

    @property
    def referencia_auditoria(self):
        return self.orden.numero

    @property
    def numero_texto(self):
        return f'COT-{self.pk:04d}'

    @property
    def total(self):
        return _dinero(self.mano_obra + self.repuestos + self.otros_cargos)

    @property
    def valida_hasta(self):
        return timezone.localdate(self.fecha_emision) + timedelta(days=self.vigencia_dias)

    @property
    def vencida(self):
        return self.estado == self.Estado.PENDIENTE and timezone.localdate() > self.valida_hasta

    @property
    def estado_clase(self):
        return {'PENDIENTE': 'warning', 'APROBADA': 'success', 'RECHAZADA': 'danger'}[self.estado]


class ConsumoRepuesto(models.Model):
    """Repuesto usado en una orden: sale del kardex y queda ligado a la orden y al equipo."""

    orden = models.ForeignKey(OrdenTrabajo, on_delete=models.PROTECT, related_name='consumos')
    equipo = models.ForeignKey(Equipo, on_delete=models.PROTECT, related_name='consumos_repuestos',
                               editable=False)
    repuesto = models.ForeignKey(Repuesto, on_delete=models.PROTECT, related_name='consumos')
    cantidad = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    # Valores del momento del consumo: no cambian si luego cambia el repuesto.
    costo_unitario = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    kardex = models.OneToOneField(Kardex, on_delete=models.PROTECT, related_name='consumo',
                                  editable=False)
    kardex_devolucion = models.OneToOneField(Kardex, on_delete=models.PROTECT, null=True, blank=True,
                                             related_name='devolucion_de', editable=False)
    fecha = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                editable=False)

    class Meta:
        db_table = 'orden_consumos'
        ordering = ['fecha', 'id']
        verbose_name = 'consumo de repuesto'
        verbose_name_plural = 'consumos de repuestos'

    def __str__(self):
        return f'{self.orden.numero} · {self.cantidad} × {self.repuesto.codigo}'

    @property
    def referencia_auditoria(self):
        return self.orden.numero

    @property
    def devuelto(self):
        return self.kardex_devolucion_id is not None

    @property
    def subtotal(self):
        return _dinero(self.cantidad * self.precio_unitario)

    @property
    def subtotal_costo(self):
        return _dinero(self.cantidad * self.costo_unitario)


class ManoObra(models.Model):
    """Horas trabajadas en la orden, con la tarifa aplicada guardada."""

    orden = models.ForeignKey(OrdenTrabajo, on_delete=models.CASCADE, related_name='mano_obra')
    tecnico = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                related_name='horas_registradas')
    descripcion = models.CharField('trabajo realizado', max_length=200)
    horas = models.DecimalField(max_digits=6, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    tarifa_nombre = models.CharField(max_length=80, editable=False)
    tarifa_hora = models.DecimalField('tarifa aplicada por hora', max_digits=10, decimal_places=2,
                                      editable=False)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'orden_mano_obra'
        ordering = ['fecha', 'id']
        verbose_name = 'línea de mano de obra'
        verbose_name_plural = 'mano de obra'

    def __str__(self):
        return f'{self.orden.numero} · {self.horas} h'

    @property
    def referencia_auditoria(self):
        return self.orden.numero

    @property
    def subtotal(self):
        return _dinero(self.horas * self.tarifa_hora)


class OtroCargo(models.Model):
    """Cargo adicional de la orden: transporte, insumos menores, servicios de terceros..."""

    orden = models.ForeignKey(OrdenTrabajo, on_delete=models.CASCADE, related_name='otros_cargos')
    descripcion = models.CharField('concepto', max_length=200)
    monto = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'orden_otros_cargos'
        ordering = ['fecha', 'id']
        verbose_name = 'otro cargo'
        verbose_name_plural = 'otros cargos'

    def __str__(self):
        return f'{self.orden.numero} · {self.descripcion}'

    @property
    def referencia_auditoria(self):
        return self.orden.numero


def ruta_evidencia(instancia, nombre):
    """Guarda cada archivo con un nombre aleatorio: el nombre que trae el usuario nunca se usa en disco."""
    extension = os.path.splitext(nombre)[1].lower()
    return f'evidencias/{timezone.now():%Y/%m}/{uuid.uuid4().hex}{extension}'


class Evidencia(models.Model):
    """Foto o PDF que respalda la orden: cómo llegó el equipo, el trabajo y cómo quedó."""

    class Tipo(models.TextChoices):
        ANTES = 'ANTES', 'Antes de reparar'
        DURANTE = 'DURANTE', 'Durante el trabajo'
        DESPUES = 'DESPUES', 'Después de reparar'
        OTRO = 'OTRO', 'Otro documento'

    orden = models.ForeignKey(OrdenTrabajo, on_delete=models.CASCADE, related_name='evidencias')
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.ANTES)
    descripcion = models.CharField('descripción', max_length=200, blank=True)
    archivo = models.FileField(upload_to=ruta_evidencia, validators=[validar_archivo_evidencia],
                               help_text='Foto (JPG, PNG, WEBP) o PDF de hasta 5 MB.')
    nombre_original = models.CharField(max_length=150, editable=False)
    subido_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                   editable=False, related_name='evidencias_subidas')
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'orden_evidencias'
        ordering = ['fecha', 'id']
        verbose_name = 'evidencia'
        verbose_name_plural = 'evidencias'

    def __str__(self):
        return f'{self.orden.numero} · {self.get_tipo_display()} · {self.nombre_original}'

    @property
    def referencia_auditoria(self):
        return self.orden.numero

    @property
    def es_imagen(self):
        return os.path.splitext(self.archivo.name)[1].lower() in EXTENSIONES_IMAGEN

    @property
    def tipo_clase(self):
        return {'ANTES': 'warning', 'DURANTE': 'info', 'DESPUES': 'success',
                'OTRO': 'secondary'}[self.tipo]


class CierreTecnico(models.Model):
    """Cierre técnico: lo que se hizo y cómo salió la prueba final. Es requisito para finalizar la orden."""

    orden = models.OneToOneField(OrdenTrabajo, on_delete=models.CASCADE, related_name='cierre_tecnico')
    trabajo_realizado = models.TextField('trabajo realizado')
    resultado_pruebas = models.TextField('resultado de las pruebas')
    pruebas_ok = models.BooleanField('la prueba final fue satisfactoria', default=False)
    recomendaciones = models.TextField('recomendaciones al cliente', blank=True)
    cerrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                    editable=False, related_name='cierres_tecnicos')
    fecha = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orden_cierres_tecnicos'
        verbose_name = 'cierre técnico'
        verbose_name_plural = 'cierres técnicos'

    def __str__(self):
        return f'Cierre técnico de {self.orden.numero}'

    @property
    def referencia_auditoria(self):
        return self.orden.numero


class Entrega(models.Model):
    """Acta de entrega del equipo al cliente. Guarda el total de ese momento."""

    orden = models.OneToOneField(OrdenTrabajo, on_delete=models.PROTECT, related_name='entrega')
    recibido_por = models.CharField('nombre de quien recibe', max_length=120)
    documento_recibe = models.CharField('cédula o documento de quien recibe', max_length=40)
    conforme = models.BooleanField('el cliente está conforme con el trabajo', default=True)
    observaciones = models.TextField(blank=True)
    total_cobrado = models.DecimalField('total a cobrar', max_digits=12, decimal_places=2,
                                        editable=False)
    entregada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                      editable=False, related_name='entregas_hechas')
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'orden_entregas'
        verbose_name = 'entrega'
        verbose_name_plural = 'entregas'

    def __str__(self):
        return f'Entrega de {self.orden.numero}'

    @property
    def referencia_auditoria(self):
        return self.orden.numero
