"""Reglas de negocio de las órdenes de trabajo. Los cambios importantes pasan por aquí:

- `cambiar_estado`      : ciclo de la orden y sus condiciones
- `asignar_tecnico`     : técnicos y choque de horarios
- `consumir_repuesto`   : descuenta el kardex y deja el vínculo
- `registrar_horas`     : mano de obra con la tarifa del momento
- `responder_cotizacion`: aprobación o rechazo del cliente
- `agregar_evidencia`  : fotos y PDF que respaldan la orden
- `registrar_cierre`   : trabajo realizado y resultado de la prueba final
- `registrar_entrega`  : acta de entrega al cliente (pasa la orden a Entregada)

Todas lanzan `ErrorOrden` con un mensaje claro cuando la regla no se cumple.
"""
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from cuentas.permisos import TECNICO
from garantias.services import verificar_garantia
from inventario.models import Kardex
from inventario.services import StockInsuficiente, registrar_movimiento

from .models import (Asignacion, CambioEstado, CierreTecnico, ConsumoRepuesto, Cotizacion,
                     Entrega, Evidencia, ManoObra, OrdenTrabajo, OtroCargo)

Estado = OrdenTrabajo.Estado


class ErrorOrden(Exception):
    """No se cumple una regla de la orden (el mensaje se muestra al usuario)."""


# de qué estado se puede pasar a cuáles.
TRANSICIONES = {
    Estado.BORRADOR: (Estado.ASIGNADA, Estado.CANCELADA),
    Estado.ASIGNADA: (Estado.EN_DIAGNOSTICO, Estado.CANCELADA),
    Estado.EN_DIAGNOSTICO: (Estado.ESPERANDO_APROBACION, Estado.EN_REPARACION, Estado.CANCELADA),
    Estado.ESPERANDO_APROBACION: (Estado.EN_REPARACION, Estado.EN_DIAGNOSTICO, Estado.CANCELADA),
    Estado.EN_REPARACION: (Estado.EN_PRUEBA, Estado.CANCELADA),
    Estado.EN_PRUEBA: (Estado.FINALIZADA, Estado.EN_REPARACION),
    Estado.FINALIZADA: (Estado.ENTREGADA,),
    Estado.ENTREGADA: (),
    Estado.CANCELADA: (),
}

# Pasos que solo hace quien gestiona (Administrador/Supervisor); el resto los hace quien opera (Técnico).
SOLO_GESTION = (Estado.ASIGNADA, Estado.ENTREGADA, Estado.CANCELADA)

# Texto del botón de cada paso: (estado actual, nuevo) -> texto; si no está, el del nuevo estado.
ETIQUETAS = {
    Estado.ASIGNADA: '📌 Marcar como asignada',
    Estado.EN_DIAGNOSTICO: '🔍 Iniciar diagnóstico',
    Estado.ESPERANDO_APROBACION: '📨 Enviar a aprobación del cliente',
    Estado.EN_REPARACION: '🛠️ Iniciar reparación',
    Estado.EN_PRUEBA: '🧪 Pasar a prueba',
    Estado.FINALIZADA: '✅ Finalizar',
    Estado.ENTREGADA: '📦 Entregar al cliente',
    Estado.CANCELADA: '✖ Cancelar orden',
    (Estado.ESPERANDO_APROBACION, Estado.EN_DIAGNOSTICO): '↩ Volver a diagnóstico',
    (Estado.EN_PRUEBA, Estado.EN_REPARACION): '↩ Volver a reparación (falló la prueba)',
}


def etiqueta_paso(actual, nuevo):
    return ETIQUETAS.get((actual, nuevo), ETIQUETAS[nuevo])


# ---------------------------------------------------------------- técnicos
def ordenes_en_conflicto(tecnico, inicio, fin, excluir=None):
    """Órdenes activas del técnico cuyo horario se cruza con [inicio, fin)."""
    ordenes = OrdenTrabajo.objects.filter(
        asignaciones__tecnico=tecnico, estado__in=OrdenTrabajo.OCUPAN_HORARIO,
        inicio_programado__lt=fin, fin_programado__gt=inicio)
    if excluir is not None:
        ordenes = ordenes.exclude(pk=excluir.pk)
    return list(ordenes.distinct())


def _texto_conflicto(tecnico, ordenes):
    detalle = ', '.join(
        f'{o.numero} ({timezone.localtime(o.inicio_programado):%d/%m %H:%M} a '
        f'{timezone.localtime(o.fin_programado):%d/%m %H:%M})' for o in ordenes)
    return f'{tecnico.nombre_completo} ya tiene trabajo en ese horario: {detalle}.'


def verificar_horario(orden, tecnico):
    conflictos = ordenes_en_conflicto(tecnico, orden.inicio_programado, orden.fin_programado,
                                      excluir=orden)
    if conflictos:
        raise ErrorOrden(_texto_conflicto(tecnico, conflictos))


@transaction.atomic
def asignar_tecnico(orden, tecnico, usuario=None):
    if not orden.editable:
        raise ErrorOrden('La orden ya está cerrada: no se pueden cambiar sus técnicos.')
    if not tecnico.is_active or tecnico.rol is None or tecnico.rol.codigo != TECNICO:
        raise ErrorOrden('Solo se pueden asignar usuarios activos con rol Técnico.')
    if orden.asignaciones.filter(tecnico=tecnico).exists():
        raise ErrorOrden(f'{tecnico.nombre_completo} ya está asignado a esta orden.')
    verificar_horario(orden, tecnico)
    return Asignacion.objects.create(orden=orden, tecnico=tecnico, asignado_por=usuario)


@transaction.atomic
def quitar_tecnico(asignacion):
    orden = asignacion.orden
    if not orden.editable:
        raise ErrorOrden('La orden ya está cerrada: no se pueden cambiar sus técnicos.')
    if orden.estado != Estado.BORRADOR and orden.asignaciones.count() <= 1:
        raise ErrorOrden('Una orden asignada debe conservar al menos un técnico.')
    asignacion.delete()


# ---------------------------------------------------------------- estados
def _exigir_garantia_valida(orden):
    if orden.garantia is None:
        raise ErrorOrden('La orden es de garantía pero no tiene una garantía seleccionada.')
    problemas = verificar_garantia(orden.garantia, orden.equipo, orden.fecha_ingreso)
    if problemas:
        raise ErrorOrden('La garantía ya no es válida: ' + ' '.join(problemas))


@transaction.atomic
def cambiar_estado(orden, nuevo, usuario=None, nota=''):
    """Pasa la orden a `nuevo` si la transición existe y se cumplen sus condiciones."""
    actual = orden.estado
    if nuevo not in TRANSICIONES[actual]:
        raise ErrorOrden(f'No se puede pasar de «{Estado(actual).label}» a «{Estado(nuevo).label}».')

    if nuevo == Estado.ASIGNADA:
        tecnicos = [a.tecnico for a in orden.asignaciones.select_related('tecnico__rol')]
        if not tecnicos:
            raise ErrorOrden('Asigna al menos un técnico antes de marcar la orden como asignada.')
        for tecnico in tecnicos:  # otro pudo ocupar el horario mientras era borrador
            verificar_horario(orden, tecnico)

    elif nuevo == Estado.ESPERANDO_APROBACION:
        if orden.es_garantia:
            raise ErrorOrden('Una reparación en garantía no necesita aprobación del cliente.')
        if not orden.diagnostico_completo:
            raise ErrorOrden('Completa el diagnóstico (falta: ' + ', '.join(orden.faltantes_diagnostico) + ').')
        if orden.cotizacion_pendiente is None:
            raise ErrorOrden('Genera una cotización antes de enviarla a aprobación.')

    elif nuevo == Estado.EN_REPARACION and actual != Estado.EN_PRUEBA:
        if not orden.diagnostico_completo:
            raise ErrorOrden('Completa el diagnóstico antes de reparar (falta: '
                             + ', '.join(orden.faltantes_diagnostico) + ').')
        if orden.es_garantia:
            _exigir_garantia_valida(orden)
        elif orden.cotizacion_aprobada is None:
            raise ErrorOrden('El cliente debe aprobar una cotización antes de iniciar la reparación.')

    elif nuevo == Estado.FINALIZADA:
        if not orden.diagnostico_completo:
            raise ErrorOrden('No se puede finalizar sin diagnóstico completo (falta: '
                             + ', '.join(orden.faltantes_diagnostico) + ').')
        cierre = CierreTecnico.objects.filter(orden=orden).first()
        if cierre is None:
            raise ErrorOrden('Registra el cierre técnico (trabajo realizado y resultado de las '
                             'pruebas) antes de finalizar.')
        if not cierre.pruebas_ok:
            raise ErrorOrden('El cierre técnico indica que la prueba final no fue satisfactoria: '
                             'corrígelo o vuelve a reparación.')

    elif nuevo == Estado.ENTREGADA:
        if not Entrega.objects.filter(orden=orden).exists():
            raise ErrorOrden('Registra el acta de entrega (quién recibe el equipo) para entregar la orden.')

    elif nuevo == Estado.CANCELADA and not nota.strip():
        raise ErrorOrden('Escribe el motivo de la cancelación.')

    if actual == Estado.EN_PRUEBA and nuevo == Estado.EN_REPARACION:
        # La prueba falló: el cierre anterior ya no vale y se debe confirmar de nuevo.
        CierreTecnico.objects.filter(orden=orden, pruebas_ok=True).update(pruebas_ok=False)

    orden.estado = nuevo
    campos = ['estado']
    if nuevo == Estado.FINALIZADA:
        orden.fecha_finalizacion = timezone.now()
        campos.append('fecha_finalizacion')
    elif nuevo == Estado.ENTREGADA:
        orden.fecha_entrega = timezone.now()
        campos.append('fecha_entrega')
    orden.save(update_fields=campos)
    CambioEstado.objects.create(orden=orden, estado_anterior=actual, estado_nuevo=nuevo,
                                usuario=usuario, nota=nota.strip()[:250])
    return orden


# ---------------------------------------------------------------- cotización
@transaction.atomic
def crear_cotizacion(orden, usuario=None, **datos):
    if orden.es_garantia:
        raise ErrorOrden('Las reparaciones en garantía no llevan cotización.')
    if orden.estado != Estado.EN_DIAGNOSTICO:
        raise ErrorOrden('Solo se cotiza mientras la orden está en diagnóstico.')
    if not orden.diagnostico_completo:
        raise ErrorOrden('Completa el diagnóstico antes de cotizar (falta: '
                         + ', '.join(orden.faltantes_diagnostico) + ').')
    if orden.cotizacion_pendiente is not None:
        raise ErrorOrden('Ya hay una cotización pendiente: regístrale la respuesta del cliente.')
    return Cotizacion.objects.create(orden=orden, creada_por=usuario, **datos)


@transaction.atomic
def responder_cotizacion(cotizacion, aprobar, respondida_por, nota='', usuario=None):
    if cotizacion.estado != Cotizacion.Estado.PENDIENTE:
        raise ErrorOrden('Esta cotización ya tiene respuesta.')
    if not respondida_por.strip():
        raise ErrorOrden('Indica el nombre del cliente que responde.')
    if aprobar and cotizacion.vencida:
        raise ErrorOrden(f'La cotización venció el {cotizacion.valida_hasta:%d/%m/%Y}: genera una nueva.')
    cotizacion.estado = Cotizacion.Estado.APROBADA if aprobar else Cotizacion.Estado.RECHAZADA
    cotizacion.respondida_en = timezone.now()
    cotizacion.respondida_por = respondida_por.strip()
    cotizacion.respuesta_nota = nota.strip()
    cotizacion.save()
    return cotizacion


# ---------------------------------------------------------------- repuestos
def _exigir_admite_costos(orden):
    if not orden.admite_costos:
        raise ErrorOrden('Solo se registran repuestos, horas y cargos mientras la orden está en '
                         'diagnóstico, reparación o prueba.')


@transaction.atomic
def consumir_repuesto(orden, repuesto, cantidad, usuario=None):
    """Saca el repuesto del inventario (kardex) y lo deja ligado a la orden y a su equipo."""
    _exigir_admite_costos(orden)
    cantidad = Decimal(cantidad)
    try:
        movimiento = registrar_movimiento(
            repuesto, Kardex.Tipo.SALIDA, cantidad, usuario=usuario,
            motivo=f'{orden.numero} · {orden.equipo.codigo_interno}')
    except (StockInsuficiente, ValueError) as error:
        raise ErrorOrden(str(error))
    repuesto.refresh_from_db()
    return ConsumoRepuesto.objects.create(
        orden=orden, equipo=orden.equipo, repuesto=repuesto, cantidad=cantidad,
        costo_unitario=movimiento.costo_unitario, precio_unitario=repuesto.precio_venta,
        kardex=movimiento, usuario=usuario)


@transaction.atomic
def devolver_repuesto(consumo, usuario=None):
    """Regresa al inventario un repuesto que no se usó; la línea queda como devuelta."""
    if consumo.devuelto:
        raise ErrorOrden('Este repuesto ya fue devuelto.')
    if not consumo.orden.admite_costos:
        raise ErrorOrden('La orden ya no admite cambios en los repuestos.')
    movimiento = registrar_movimiento(
        consumo.repuesto, Kardex.Tipo.ENTRADA, consumo.cantidad, usuario=usuario,
        motivo=f'Devolución de {consumo.orden.numero}')
    consumo.kardex_devolucion = movimiento
    consumo.save(update_fields=['kardex_devolucion'])
    return consumo


# ---------------------------------------------------------------- mano de obra
@transaction.atomic
def registrar_horas(orden, tecnico, descripcion, horas, tarifa):
    """Guarda las horas con el valor de la tarifa de HOY (no cambia si la tarifa cambia)."""
    _exigir_admite_costos(orden)
    return ManoObra.objects.create(
        orden=orden, tecnico=tecnico, descripcion=descripcion, horas=horas,
        tarifa_nombre=tarifa.nombre, tarifa_hora=tarifa.valor_hora)


def agregar_cargo(orden, descripcion, monto):
    _exigir_admite_costos(orden)
    return OtroCargo.objects.create(orden=orden, descripcion=descripcion, monto=monto)


def eliminar_linea(linea):
    """Elimina una línea de mano de obra u otro cargo (corrección de errores)."""
    _exigir_admite_costos(linea.orden)
    linea.delete()


# ---------------------------------------------------------------- evidencias
@transaction.atomic
def agregar_evidencia(orden, archivo, tipo, descripcion='', usuario=None):
    if not orden.admite_evidencias:
        raise ErrorOrden('La orden ya está entregada o cancelada: no se agregan evidencias.')
    return Evidencia.objects.create(orden=orden, archivo=archivo, tipo=tipo,
                                    descripcion=descripcion.strip(),
                                    nombre_original=archivo.name[-150:], subido_por=usuario)


@transaction.atomic
def eliminar_evidencia(evidencia):
    if not evidencia.orden.admite_evidencias:
        raise ErrorOrden('La orden ya está entregada o cancelada: sus evidencias no se pueden quitar.')
    evidencia.archivo.delete(save=False)  # borra también el archivo del disco
    evidencia.delete()


# ---------------------------------------------------------------- cierre técnico
@transaction.atomic
def registrar_cierre(orden, usuario, trabajo_realizado, resultado_pruebas, pruebas_ok,
                     recomendaciones=''):
    """Crea o corrige el cierre técnico mientras la orden está en prueba."""
    if orden.estado != Estado.EN_PRUEBA:
        raise ErrorOrden('El cierre técnico se registra mientras la orden está «En prueba».')
    if not orden.diagnostico_completo:
        raise ErrorOrden('El diagnóstico está incompleto (falta: '
                         + ', '.join(orden.faltantes_diagnostico) + ').')
    if not trabajo_realizado.strip() or not resultado_pruebas.strip():
        raise ErrorOrden('Describe el trabajo realizado y el resultado de las pruebas.')
    cierre, _ = CierreTecnico.objects.update_or_create(
        orden=orden,
        defaults={'trabajo_realizado': trabajo_realizado.strip(),
                  'resultado_pruebas': resultado_pruebas.strip(), 'pruebas_ok': pruebas_ok,
                  'recomendaciones': recomendaciones.strip(), 'cerrado_por': usuario})
    return cierre


# ---------------------------------------------------------------- entrega
@transaction.atomic
def registrar_entrega(orden, usuario, recibido_por, documento_recibe, conforme, observaciones=''):
    """Guarda el acta de entrega y pasa la orden a «Entregada»."""
    if orden.estado != Estado.FINALIZADA:
        raise ErrorOrden('Solo se entrega una orden finalizada.')
    if Entrega.objects.filter(orden=orden).exists():
        raise ErrorOrden('La orden ya tiene acta de entrega.')
    if not recibido_por.strip() or not documento_recibe.strip():
        raise ErrorOrden('Indica el nombre y el documento de quien recibe el equipo.')
    if not conforme and not observaciones.strip():
        raise ErrorOrden('Si el cliente no está conforme, escribe la observación.')
    Entrega.objects.create(orden=orden, recibido_por=recibido_por.strip(),
                           documento_recibe=documento_recibe.strip(), conforme=conforme,
                           observaciones=observaciones.strip(), total_cobrado=orden.total_a_cobrar,
                           entregada_por=usuario)
    return cambiar_estado(orden, Estado.ENTREGADA, usuario, f'Recibe: {recibido_por.strip()}')
