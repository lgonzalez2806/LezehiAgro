"""Pruebas de órdenes de trabajo. Cada clase corresponde a un requisito."""
import shutil
import tempfile
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from clientes.models import Cliente
from cuentas.models import Rol, Usuario
from cuentas.permisos import ADMIN, SUPERVISOR, TECNICO
from equipos.models import Equipo
from garantias.models import Garantia
from inventario.models import Kardex, Repuesto
from inventario.services import registrar_movimiento

from . import services
from .forms import DiagnosticoForm, OrdenForm
from .models import CierreTecnico, Cotizacion, Entrega, Evidencia, OrdenTrabajo, Tarifa
from .services import ErrorOrden

Estado = OrdenTrabajo.Estado
CLAVE = 'Clave-Segura-123'
HOY = date.today()


def hora(dias, h):
    """Fecha y hora (con zona horaria) de dentro de `dias` días a las `h` horas."""
    return timezone.make_aware(datetime.combine(HOY + timedelta(days=dias), time(h)))


def usuario(username, codigo_rol, **extra):
    rol, _ = Rol.objects.get_or_create(codigo=codigo_rol, defaults={'nombre': codigo_rol.title()})
    return Usuario.objects.create_user(username, f'{username}@x.com', CLAVE, rol=rol,
                                       first_name=username.title(), **extra)


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Una sola vez por clase (crear usuarios cifra la contraseña y es lento).
        cls.admin = usuario('ana', ADMIN)
        cls.supervisor = usuario('samuel', SUPERVISOR)
        cls.tecnico = usuario('tomas', TECNICO)
        cls.tecnico2 = usuario('teresa', TECNICO)
        cliente = Cliente.objects.create(nombre='Finca A', documento='1-1', telefono='6000')
        cls.equipo = Equipo.objects.create(cliente=cliente, codigo_interno='TR-1', numero_serie='S1',
                                           marca='JD', modelo='X', anio=2020)
        cls.equipo2 = Equipo.objects.create(cliente=cliente, codigo_interno='TR-2', numero_serie='S2',
                                            marca='JD', modelo='X', anio=2020)
        cls.tarifa = Tarifa.objects.create(nombre='General', valor_hora=Decimal('15.00'))
        cls.repuesto = Repuesto.objects.create(codigo='R1', nombre='Filtro', costo=Decimal('10.00'),
                                               precio_venta=Decimal('12.00'))
        registrar_movimiento(cls.repuesto, Kardex.Tipo.ENTRADA, 10)

    def orden(self, equipo=None, dias=1, desde=8, hasta=12, **extra):
        datos = dict(equipo=equipo or self.equipo, inicio_programado=hora(dias, desde),
                     fin_programado=hora(dias, hasta), falla_reportada='No arranca.')
        datos.update(extra)
        return OrdenTrabajo.objects.create(**datos)

    def diagnosticar(self, orden):
        orden.diagnostico, orden.causa_probable = 'Bomba dañada', 'Desgaste'
        orden.severidad = OrdenTrabajo.Severidad.GRAVE
        orden.condicion_equipo = OrdenTrabajo.Condicion.INMOVILIZADO
        orden.save()

    def en_diagnostico(self, **extra):
        orden = self.orden(**extra)
        services.asignar_tecnico(orden, self.tecnico, self.supervisor)
        services.cambiar_estado(orden, Estado.ASIGNADA)
        services.cambiar_estado(orden, Estado.EN_DIAGNOSTICO)
        return orden

    def cotizar_y_aprobar(self, orden):
        self.diagnosticar(orden)
        services.crear_cotizacion(orden, detalle='Cambio de bomba', mano_obra=Decimal('100'),
                                  repuestos=Decimal('50'), otros_cargos=Decimal('0'))
        services.cambiar_estado(orden, Estado.ESPERANDO_APROBACION)
        services.responder_cotizacion(orden.cotizacion_pendiente, True, 'Carlos')

    def en_reparacion(self, **extra):
        orden = self.en_diagnostico(**extra)
        self.cotizar_y_aprobar(orden)
        services.cambiar_estado(orden, Estado.EN_REPARACION)
        return orden

    def en_prueba(self, **extra):
        orden = self.en_reparacion(**extra)
        services.cambiar_estado(orden, Estado.EN_PRUEBA)
        return orden

    def cerrar(self, orden, pruebas_ok=True):
        return services.registrar_cierre(orden, self.tecnico, 'Cambio de bomba', 'Presión normal',
                                         pruebas_ok, 'Revisar en 6 meses')

    def finalizada(self, **extra):
        orden = self.en_prueba(**extra)
        self.cerrar(orden)
        services.cambiar_estado(orden, Estado.FINALIZADA, self.tecnico)
        return orden


class CicloDeLaOrdenTests(Base):
    def test_los_nueve_estados_en_orden(self):
        self.assertEqual([e.label for e in Estado], [
            'Borrador', 'Asignada', 'En diagnóstico', 'Esperando aprobación', 'En reparación',
            'En prueba', 'Finalizada', 'Entregada', 'Cancelada'])

    def test_numero_automatico_y_consecutivo(self):
        self.assertEqual(self.orden().numero, 'OT-0001')
        self.assertEqual(self.orden().numero, 'OT-0002')

    def test_nace_en_borrador(self):
        self.assertEqual(self.orden().estado, Estado.BORRADOR)

    def test_recorrido_completo_y_su_historial(self):
        orden = self.finalizada()
        services.registrar_entrega(orden, self.supervisor, 'Carlos Mendoza', '8-123-456', True)
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Estado.ENTREGADA)
        self.assertIsNotNone(orden.fecha_finalizacion)
        self.assertIsNotNone(orden.fecha_entrega)
        self.assertEqual([c.estado_nuevo for c in orden.cambios.order_by('id')], [
            'ASIGNADA', 'EN_DIAGNOSTICO', 'ESPERANDO_APROBACION', 'EN_REPARACION',
            'EN_PRUEBA', 'FINALIZADA', 'ENTREGADA'])

    def test_no_se_puede_saltar_pasos(self):
        orden = self.orden()
        with self.assertRaises(ErrorOrden):
            services.cambiar_estado(orden, Estado.EN_REPARACION)
        with self.assertRaises(ErrorOrden):
            services.cambiar_estado(orden, Estado.FINALIZADA)

    def test_asignada_exige_un_tecnico(self):
        with self.assertRaisesMessage(ErrorOrden, 'Asigna al menos un técnico'):
            services.cambiar_estado(self.orden(), Estado.ASIGNADA)

    def test_la_prueba_fallida_vuelve_a_reparacion(self):
        orden = self.en_reparacion()
        services.cambiar_estado(orden, Estado.EN_PRUEBA)
        services.cambiar_estado(orden, Estado.EN_REPARACION)
        self.assertEqual(orden.estado, Estado.EN_REPARACION)

    def test_cancelar_exige_motivo_y_es_definitivo(self):
        orden = self.orden()
        with self.assertRaisesMessage(ErrorOrden, 'motivo'):
            services.cambiar_estado(orden, Estado.CANCELADA)
        services.cambiar_estado(orden, Estado.CANCELADA, nota='El cliente desistió')
        self.assertFalse(orden.editable)
        with self.assertRaises(ErrorOrden):
            services.cambiar_estado(orden, Estado.BORRADOR)

    def test_orden_cerrada_no_admite_tecnicos(self):
        orden = self.orden()
        services.cambiar_estado(orden, Estado.CANCELADA, nota='x')
        with self.assertRaises(ErrorOrden):
            services.asignar_tecnico(orden, self.tecnico)


class AsignacionDeTecnicosTests(Base):
    def test_varios_tecnicos_en_una_orden(self):
        orden = self.orden()
        services.asignar_tecnico(orden, self.tecnico, self.supervisor)
        services.asignar_tecnico(orden, self.tecnico2, self.supervisor)
        self.assertEqual(orden.asignaciones.count(), 2)

    def test_no_se_repite_el_tecnico(self):
        orden = self.orden()
        services.asignar_tecnico(orden, self.tecnico)
        with self.assertRaisesMessage(ErrorOrden, 'ya está asignado'):
            services.asignar_tecnico(orden, self.tecnico)

    def test_solo_usuarios_con_rol_tecnico(self):
        with self.assertRaisesMessage(ErrorOrden, 'rol Técnico'):
            services.asignar_tecnico(self.orden(), self.supervisor)

    def test_choque_de_horario_con_una_orden_activa(self):
        a = self.en_diagnostico(dias=1, desde=8, hasta=12)
        b = self.orden(equipo=self.equipo2, dias=1, desde=10, hasta=14)   # se cruza 10-12
        with self.assertRaisesMessage(ErrorOrden, 'ya tiene trabajo en ese horario'):
            services.asignar_tecnico(b, self.tecnico)
        self.assertEqual(b.asignaciones.count(), 0)
        self.assertEqual(a.asignaciones.count(), 1)

    def test_horarios_seguidos_no_chocan(self):
        self.en_diagnostico(dias=1, desde=8, hasta=12)
        b = self.orden(equipo=self.equipo2, dias=1, desde=12, hasta=15)   # empieza cuando termina la otra
        services.asignar_tecnico(b, self.tecnico)

    def test_otro_tecnico_si_puede_en_el_mismo_horario(self):
        self.en_diagnostico(dias=1, desde=8, hasta=12)
        b = self.orden(equipo=self.equipo2, dias=1, desde=8, hasta=12)
        services.asignar_tecnico(b, self.tecnico2)

    def test_ordenes_borrador_o_cerradas_no_ocupan_horario(self):
        borrador = self.orden(dias=1)
        services.asignar_tecnico(borrador, self.tecnico)                      # borrador: no ocupa
        cancelada = self.orden(equipo=self.equipo2, dias=2)
        services.asignar_tecnico(cancelada, self.tecnico)
        services.cambiar_estado(cancelada, Estado.CANCELADA, nota='x')        # cancelada: libera
        services.asignar_tecnico(self.orden(dias=1), self.tecnico)            # mismo horario que el borrador
        services.asignar_tecnico(self.orden(dias=2), self.tecnico)            # mismo horario que la cancelada

    def test_al_pasar_a_asignada_se_revisa_de_nuevo(self):
        a, b = self.orden(dias=1), self.orden(equipo=self.equipo2, dias=1)
        services.asignar_tecnico(a, self.tecnico)
        services.asignar_tecnico(b, self.tecnico)       # ambas en borrador: aún no chocan
        services.cambiar_estado(a, Estado.ASIGNADA)
        with self.assertRaisesMessage(ErrorOrden, 'ya tiene trabajo en ese horario'):
            services.cambiar_estado(b, Estado.ASIGNADA)

    def test_una_orden_asignada_conserva_al_menos_un_tecnico(self):
        orden = self.en_diagnostico()
        with self.assertRaisesMessage(ErrorOrden, 'al menos un técnico'):
            services.quitar_tecnico(orden.asignaciones.get())

    def test_en_borrador_se_puede_quitar_el_ultimo(self):
        orden = self.orden()
        services.quitar_tecnico(services.asignar_tecnico(orden, self.tecnico))
        self.assertEqual(orden.asignaciones.count(), 0)

    def test_cambiar_el_horario_en_el_formulario_revisa_a_los_tecnicos(self):
        self.en_diagnostico(dias=1, desde=8, hasta=12)
        b = self.orden(equipo=self.equipo2, dias=2, desde=8, hasta=12)
        services.asignar_tecnico(b, self.tecnico)
        datos = self.datos_orden(equipo=self.equipo2.pk, inicio_programado=hora(1, 9).strftime('%Y-%m-%dT%H:%M'),
                                 fin_programado=hora(1, 11).strftime('%Y-%m-%dT%H:%M'))
        form = OrdenForm(datos, instance=b)
        self.assertFalse(form.is_valid())
        self.assertIn('choca con otra orden', ' '.join(form.non_field_errors()))

    def datos_orden(self, **extra):
        datos = {'equipo': self.equipo.pk, 'fecha_ingreso': HOY.isoformat(),
                 'inicio_programado': hora(5, 8).strftime('%Y-%m-%dT%H:%M'),
                 'fin_programado': hora(5, 12).strftime('%Y-%m-%dT%H:%M'),
                 'falla_reportada': 'Ruido raro', 'prioridad': 'MEDIA', 'tipo_cobertura': 'CLIENTE'}
        datos.update(extra)
        return datos

    def test_el_fin_debe_ser_posterior_al_inicio(self):
        form = OrdenForm(self.datos_orden(fin_programado=hora(5, 7).strftime('%Y-%m-%dT%H:%M')))
        self.assertFalse(form.is_valid())
        self.assertIn('fin_programado', form.errors)


class DiagnosticoYSeveridadTests(Base):
    def test_el_formulario_exige_todos_los_datos_del_diagnostico(self):
        form = DiagnosticoForm({'prioridad': 'ALTA'}, instance=self.orden())
        self.assertFalse(form.is_valid())
        self.assertEqual(set(form.errors), {'diagnostico', 'causa_probable', 'severidad', 'condicion_equipo'})

    def test_el_formulario_guarda_el_diagnostico(self):
        orden = self.orden()
        form = DiagnosticoForm({'diagnostico': 'Bomba', 'causa_probable': 'Desgaste', 'prioridad': 'URGENTE',
                                'severidad': 'CRITICA', 'condicion_equipo': 'RIESGO'}, instance=orden)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        orden.refresh_from_db()
        self.assertEqual((orden.prioridad, orden.severidad, orden.condicion_equipo),
                         ('URGENTE', 'CRITICA', 'RIESGO'))
        self.assertTrue(orden.diagnostico_completo)

    def test_sin_diagnostico_completo_no_se_repara(self):
        orden = self.en_diagnostico(tipo_cobertura='CLIENTE')
        orden.diagnostico = 'Algo'
        orden.save()
        with self.assertRaisesMessage(ErrorOrden, 'causa probable'):
            services.cambiar_estado(orden, Estado.EN_REPARACION)

    def test_sin_diagnostico_completo_no_se_cotiza(self):
        orden = self.en_diagnostico()
        with self.assertRaisesMessage(ErrorOrden, 'diagnóstico'):
            services.crear_cotizacion(orden, detalle='x', mano_obra=Decimal('10'), repuestos=0, otros_cargos=0)


class ConsumoDeRepuestosTests(Base):
    def test_el_consumo_descuenta_el_inventario_y_queda_vinculado(self):
        orden = self.en_reparacion()
        consumo = services.consumir_repuesto(orden, self.repuesto, Decimal('3'), self.tecnico)
        self.repuesto.refresh_from_db()
        self.assertEqual(self.repuesto.existencia, Decimal('7'))
        self.assertEqual(consumo.orden, orden)
        self.assertEqual(consumo.equipo, self.equipo)
        movimiento = consumo.kardex
        self.assertEqual((movimiento.tipo, movimiento.cantidad), (Kardex.Tipo.SALIDA, Decimal('-3')))
        self.assertEqual(movimiento.consumo.orden, orden)       # del kardex se llega a la orden
        self.assertIn(orden.numero, movimiento.motivo)
        self.assertEqual(self.equipo.consumos_repuestos.count(), 1)  # y del equipo a sus repuestos

    def test_sin_existencia_suficiente_no_consume_nada(self):
        orden = self.en_reparacion()
        with self.assertRaisesMessage(ErrorOrden, 'insuficiente'):
            services.consumir_repuesto(orden, self.repuesto, Decimal('11'), self.tecnico)
        self.repuesto.refresh_from_db()
        self.assertEqual(self.repuesto.existencia, Decimal('10'))
        self.assertEqual(orden.consumos.count(), 0)

    def test_solo_se_consume_mientras_se_trabaja(self):
        with self.assertRaisesMessage(ErrorOrden, 'diagnóstico, reparación o prueba'):
            services.consumir_repuesto(self.orden(), self.repuesto, 1)

    def test_devolver_regresa_al_inventario_y_sale_del_costo(self):
        orden = self.en_reparacion()
        consumo = services.consumir_repuesto(orden, self.repuesto, Decimal('4'), self.tecnico)
        self.assertEqual(orden.costo_repuestos, Decimal('48.00'))
        services.devolver_repuesto(consumo, self.tecnico)
        self.repuesto.refresh_from_db()
        self.assertEqual(self.repuesto.existencia, Decimal('10'))
        orden = OrdenTrabajo.objects.get(pk=orden.pk)
        self.assertEqual(orden.costo_repuestos, Decimal('0.00'))
        with self.assertRaises(ErrorOrden):
            services.devolver_repuesto(consumo)

    def test_el_inventario_ya_maneja_codigo_existencia_costo_minimo_y_movimientos(self):
        campos = {c.name for c in Repuesto._meta.get_fields()}
        self.assertTrue({'codigo', 'existencia', 'costo', 'stock_minimo'} <= campos)
        self.assertEqual({t.value for t in Kardex.Tipo}, {'ENTRADA', 'SALIDA', 'AJUSTE'})


class CosteoTests(Base):
    def test_totales_de_mano_de_obra_repuestos_y_otros_cargos(self):
        orden = self.en_reparacion()
        services.registrar_horas(orden, self.tecnico, 'Cambio de bomba', Decimal('2.5'), self.tarifa)
        services.consumir_repuesto(orden, self.repuesto, Decimal('2'), self.tecnico)
        services.agregar_cargo(orden, 'Transporte', Decimal('8.50'))
        orden = OrdenTrabajo.objects.get(pk=orden.pk)
        self.assertEqual(orden.costo_mano_obra, Decimal('37.50'))
        self.assertEqual(orden.costo_repuestos, Decimal('24.00'))
        self.assertEqual(orden.costo_repuestos_interno, Decimal('20.00'))
        self.assertEqual(orden.total_otros_cargos, Decimal('8.50'))
        self.assertEqual(orden.total_orden, Decimal('70.00'))
        self.assertEqual(orden.total_a_cobrar, Decimal('70.00'))

    def test_el_costo_aplicado_no_cambia_si_cambian_las_tarifas_ni_los_precios(self):
        orden = self.en_reparacion()
        services.registrar_horas(orden, self.tecnico, 'Cambio de bomba', Decimal('2'), self.tarifa)
        services.consumir_repuesto(orden, self.repuesto, Decimal('1'), self.tecnico)
        antes = OrdenTrabajo.objects.get(pk=orden.pk).total_orden
        self.tarifa.valor_hora = Decimal('99.00')
        self.tarifa.save()
        self.repuesto.precio_venta = Decimal('500.00')
        self.repuesto.costo = Decimal('400.00')
        self.repuesto.save()
        orden = OrdenTrabajo.objects.get(pk=orden.pk)
        self.assertEqual(orden.total_orden, antes)
        self.assertEqual(orden.mano_obra.get().tarifa_hora, Decimal('15.00'))
        self.assertEqual(orden.mano_obra.get().tarifa_nombre, 'General')
        self.assertEqual(orden.consumos.get().precio_unitario, Decimal('12.00'))
        self.assertEqual(orden.consumos.get().costo_unitario, Decimal('10.00'))

    def test_horas_y_cargos_solo_mientras_se_trabaja(self):
        orden = self.orden()
        with self.assertRaises(ErrorOrden):
            services.registrar_horas(orden, self.tecnico, 'x', Decimal('1'), self.tarifa)
        with self.assertRaises(ErrorOrden):
            services.agregar_cargo(orden, 'x', Decimal('1'))

    def test_se_puede_quitar_una_linea_equivocada(self):
        orden = self.en_reparacion()
        linea = services.registrar_horas(orden, self.tecnico, 'x', Decimal('1'), self.tarifa)
        services.eliminar_linea(linea)
        self.assertEqual(OrdenTrabajo.objects.get(pk=orden.pk).costo_mano_obra, Decimal('0.00'))


class CotizacionYAprobacionTests(Base):
    def test_sin_aprobacion_no_se_inicia_la_reparacion(self):
        orden = self.en_diagnostico()
        self.diagnosticar(orden)
        with self.assertRaisesMessage(ErrorOrden, 'aprobar una cotización'):
            services.cambiar_estado(orden, Estado.EN_REPARACION)

    def test_no_se_envia_a_aprobacion_sin_cotizacion(self):
        orden = self.en_diagnostico()
        self.diagnosticar(orden)
        with self.assertRaisesMessage(ErrorOrden, 'Genera una cotización'):
            services.cambiar_estado(orden, Estado.ESPERANDO_APROBACION)

    def test_cotizacion_aprobada_permite_reparar(self):
        orden = self.en_diagnostico()
        self.cotizar_y_aprobar(orden)
        services.cambiar_estado(orden, Estado.EN_REPARACION)
        cot = orden.cotizaciones.get()
        self.assertEqual((cot.estado, cot.respondida_por, cot.total), ('APROBADA', 'Carlos', Decimal('150.00')))

    def test_cotizacion_rechazada_no_permite_reparar(self):
        orden = self.en_diagnostico()
        self.diagnosticar(orden)
        services.crear_cotizacion(orden, detalle='x', mano_obra=Decimal('100'), repuestos=0, otros_cargos=0)
        services.cambiar_estado(orden, Estado.ESPERANDO_APROBACION)
        services.responder_cotizacion(orden.cotizacion_pendiente, False, 'Carlos', 'Muy cara')
        with self.assertRaisesMessage(ErrorOrden, 'aprobar una cotización'):
            services.cambiar_estado(orden, Estado.EN_REPARACION)
        services.cambiar_estado(orden, Estado.EN_DIAGNOSTICO)      # puede volver a cotizar
        services.crear_cotizacion(orden, detalle='x', mano_obra=Decimal('60'), repuestos=0, otros_cargos=0)

    def test_una_cotizacion_vencida_no_se_aprueba(self):
        orden = self.en_diagnostico()
        self.diagnosticar(orden)
        cot = services.crear_cotizacion(orden, detalle='x', mano_obra=Decimal('10'), repuestos=0, otros_cargos=0)
        Cotizacion.objects.filter(pk=cot.pk).update(fecha_emision=timezone.now() - timedelta(days=30))
        cot.refresh_from_db()
        self.assertTrue(cot.vencida)
        with self.assertRaisesMessage(ErrorOrden, 'venció'):
            services.responder_cotizacion(cot, True, 'Carlos')

    def test_una_cotizacion_solo_se_responde_una_vez(self):
        orden = self.en_diagnostico()
        self.cotizar_y_aprobar(orden)
        with self.assertRaisesMessage(ErrorOrden, 'ya tiene respuesta'):
            services.responder_cotizacion(orden.cotizaciones.get(), False, 'Carlos')

    def test_solo_una_cotizacion_pendiente_a_la_vez(self):
        orden = self.en_diagnostico()
        self.diagnosticar(orden)
        services.crear_cotizacion(orden, detalle='x', mano_obra=Decimal('10'), repuestos=0, otros_cargos=0)
        with self.assertRaisesMessage(ErrorOrden, 'cotización pendiente'):
            services.crear_cotizacion(orden, detalle='y', mano_obra=Decimal('10'), repuestos=0, otros_cargos=0)

    def test_se_exige_el_nombre_de_quien_responde(self):
        orden = self.en_diagnostico()
        self.diagnosticar(orden)
        cot = services.crear_cotizacion(orden, detalle='x', mano_obra=Decimal('10'), repuestos=0, otros_cargos=0)
        with self.assertRaisesMessage(ErrorOrden, 'nombre del cliente'):
            services.responder_cotizacion(cot, True, '  ')

    def test_avisa_si_el_total_supera_la_cotizacion_aprobada(self):
        orden = self.en_reparacion()                      # cotizada en 150
        services.agregar_cargo(orden, 'Imprevisto', Decimal('160'))
        self.assertTrue(OrdenTrabajo.objects.get(pk=orden.pk).excede_cotizacion)


class ValidacionDeGarantiaTests(Base):
    def garantia(self, **extra):
        datos = dict(equipo=self.equipo, referencia='F-1', fecha_inicio=HOY - timedelta(days=10),
                     fecha_fin=HOY + timedelta(days=100), condiciones='Cubre motor.')
        datos.update(extra)
        return Garantia.objects.create(**datos)

    def datos(self, garantia, **extra):
        datos = {'equipo': self.equipo.pk, 'fecha_ingreso': HOY.isoformat(),
                 'inicio_programado': hora(5, 8).strftime('%Y-%m-%dT%H:%M'),
                 'fin_programado': hora(5, 12).strftime('%Y-%m-%dT%H:%M'),
                 'falla_reportada': 'Falla', 'prioridad': 'MEDIA', 'tipo_cobertura': 'GARANTIA',
                 'garantia': garantia.pk if garantia else '', 'garantia_condiciones_ok': 'on'}
        datos.update(extra)
        return datos

    def test_garantia_valida_se_acepta_y_guarda_la_validacion(self):
        form = OrdenForm(self.datos(self.garantia()))
        self.assertTrue(form.is_valid(), form.errors)
        orden = form.save()
        self.assertTrue(orden.es_garantia)
        self.assertIsNotNone(orden.garantia_validada_en)

    def test_exige_elegir_la_garantia(self):
        form = OrdenForm(self.datos(None))
        self.assertFalse(form.is_valid())
        self.assertIn('garantia', form.errors)

    def test_rechaza_garantia_de_otro_equipo(self):
        form = OrdenForm(self.datos(self.garantia(equipo=self.equipo2)))
        self.assertFalse(form.is_valid())
        self.assertIn('no cubre', ' '.join(form.errors['garantia']))

    def test_rechaza_garantia_vencida_o_por_iniciar(self):
        vencida = self.garantia(fecha_fin=HOY - timedelta(days=1))
        self.assertIn('venció', ' '.join(OrdenForm(self.datos(vencida)).errors['garantia']))
        futura = self.garantia(referencia='F-2', fecha_inicio=HOY + timedelta(days=3))
        self.assertIn('inicia', ' '.join(OrdenForm(self.datos(futura)).errors['garantia']))

    def test_rechaza_garantia_sin_condiciones(self):
        sin = self.garantia(condiciones='')
        self.assertIn('condiciones', ' '.join(OrdenForm(self.datos(sin)).errors['garantia']))

    def test_la_fecha_de_ingreso_es_la_que_cuenta(self):
        g = self.garantia(fecha_fin=HOY + timedelta(days=100))
        ingreso_tarde = (HOY + timedelta(days=200)).isoformat()
        self.assertIn('venció', ' '.join(OrdenForm(self.datos(g, fecha_ingreso=ingreso_tarde)).errors['garantia']))

    def test_exige_confirmar_las_condiciones(self):
        datos = self.datos(self.garantia())
        del datos['garantia_condiciones_ok']
        form = OrdenForm(datos)
        self.assertFalse(form.is_valid())
        self.assertIn('garantia_condiciones_ok', form.errors)

    def test_cobertura_cliente_ignora_la_garantia(self):
        form = OrdenForm(self.datos(self.garantia(), tipo_cobertura='CLIENTE'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNone(form.save().garantia)

    def test_la_garantia_se_revisa_otra_vez_al_iniciar_la_reparacion(self):
        g = self.garantia()
        orden = self.en_diagnostico(tipo_cobertura='GARANTIA', garantia=g, garantia_condiciones_ok=True)
        self.diagnosticar(orden)
        g.activa = False
        g.save()
        with self.assertRaisesMessage(ErrorOrden, 'garantía ya no es válida'):
            services.cambiar_estado(orden, Estado.EN_REPARACION)

    def test_la_garantia_no_pasa_por_cotizacion_y_no_se_cobra(self):
        orden = self.en_diagnostico(tipo_cobertura='GARANTIA', garantia=self.garantia(),
                                    garantia_condiciones_ok=True)
        self.diagnosticar(orden)
        with self.assertRaisesMessage(ErrorOrden, 'no necesita aprobación'):
            services.cambiar_estado(orden, Estado.ESPERANDO_APROBACION)
        with self.assertRaisesMessage(ErrorOrden, 'no llevan cotización'):
            services.crear_cotizacion(orden, detalle='x', mano_obra=Decimal('1'), repuestos=0, otros_cargos=0)
        services.cambiar_estado(orden, Estado.EN_REPARACION)            # sin aprobación del cliente
        services.registrar_horas(orden, self.tecnico, 'x', Decimal('2'), self.tarifa)
        orden = OrdenTrabajo.objects.get(pk=orden.pk)
        self.assertEqual(orden.total_orden, Decimal('30.00'))
        self.assertEqual(orden.total_a_cobrar, Decimal('0.00'))


class PantallasYPermisosTests(Base):
    def entrar(self, usuario):
        self.client.login(username=usuario.username, password=CLAVE)

    def test_supervisor_crea_la_orden_y_el_tecnico_no(self):
        datos = {'equipo': self.equipo.pk, 'fecha_ingreso': HOY.isoformat(),
                 'inicio_programado': hora(5, 8).strftime('%Y-%m-%dT%H:%M'),
                 'fin_programado': hora(5, 12).strftime('%Y-%m-%dT%H:%M'),
                 'falla_reportada': 'Falla', 'prioridad': 'ALTA', 'tipo_cobertura': 'CLIENTE'}
        self.entrar(self.tecnico)
        self.assertEqual(self.client.post(reverse('ordenes:crear'), datos).status_code, 403)
        self.client.logout()
        self.entrar(self.supervisor)
        r = self.client.post(reverse('ordenes:crear'), datos)
        orden = OrdenTrabajo.objects.get()
        self.assertRedirects(r, reverse('ordenes:detalle', args=[orden.pk]))
        self.assertEqual((orden.estado, orden.creada_por), (Estado.BORRADOR, self.supervisor))

    def test_flujo_por_pantallas(self):
        orden = self.orden()
        self.entrar(self.supervisor)
        self.client.post(reverse('ordenes:tecnico_asignar', args=[orden.pk]), {'tecnico': self.tecnico.pk})
        self.client.post(reverse('ordenes:estado', args=[orden.pk]), {'estado': 'ASIGNADA'})
        self.client.logout()
        self.entrar(self.tecnico)
        self.client.post(reverse('ordenes:estado', args=[orden.pk]), {'estado': 'EN_DIAGNOSTICO'})
        r = self.client.post(reverse('ordenes:diagnostico', args=[orden.pk]), {
            'diagnostico': 'Bomba', 'causa_probable': 'Desgaste', 'prioridad': 'ALTA',
            'severidad': 'GRAVE', 'condicion_equipo': 'INMOVILIZADO'})
        self.assertRedirects(r, reverse('ordenes:detalle', args=[orden.pk]))
        orden.refresh_from_db()
        self.assertEqual((orden.estado, orden.severidad), (Estado.EN_DIAGNOSTICO, 'GRAVE'))
        self.assertEqual(self.client.get(reverse('ordenes:detalle', args=[orden.pk])).status_code, 200)

    def test_el_tecnico_no_puede_cancelar_ni_entregar(self):
        orden = self.en_diagnostico()
        self.entrar(self.tecnico)
        r = self.client.post(reverse('ordenes:estado', args=[orden.pk]), {'estado': 'CANCELADA', 'nota': 'x'})
        self.assertEqual(r.status_code, 403)
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Estado.EN_DIAGNOSTICO)

    def test_el_supervisor_no_registra_trabajo_tecnico(self):
        orden = self.en_reparacion()
        self.entrar(self.supervisor)
        r = self.client.post(reverse('ordenes:estado', args=[orden.pk]), {'estado': 'EN_PRUEBA'})
        self.assertEqual(r.status_code, 403)
        r = self.client.post(reverse('ordenes:consumir', args=[orden.pk]),
                             {'repuesto': self.repuesto.pk, 'cantidad': '1'})
        self.assertEqual(r.status_code, 403)

    def test_un_tecnico_no_asignado_no_opera_la_orden(self):
        orden = self.en_reparacion()                # asignada a «tomas»
        self.entrar(self.tecnico2)
        r = self.client.post(reverse('ordenes:consumir', args=[orden.pk]),
                             {'repuesto': self.repuesto.pk, 'cantidad': '1'})
        self.assertRedirects(r, reverse('ordenes:detalle', args=[orden.pk]))
        self.assertEqual(orden.consumos.count(), 0)
        r = self.client.post(reverse('ordenes:estado', args=[orden.pk]), {'estado': 'EN_PRUEBA'})
        self.assertEqual(r.status_code, 403)

    def test_el_tecnico_asignado_consume_repuestos(self):
        orden = self.en_reparacion()
        self.entrar(self.tecnico)
        self.client.post(reverse('ordenes:consumir', args=[orden.pk]),
                         {'repuesto': self.repuesto.pk, 'cantidad': '2'})
        self.assertEqual(orden.consumos.get().cantidad, Decimal('2'))
        self.repuesto.refresh_from_db()
        self.assertEqual(self.repuesto.existencia, Decimal('8'))

    def test_un_error_de_regla_se_muestra_y_no_cambia_nada(self):
        orden = self.orden()
        self.entrar(self.supervisor)
        r = self.client.post(reverse('ordenes:estado', args=[orden.pk]), {'estado': 'ASIGNADA'}, follow=True)
        self.assertContains(r, 'Asigna al menos un técnico')
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Estado.BORRADOR)

    def test_orden_cerrada_no_se_edita(self):
        orden = self.orden()
        services.cambiar_estado(orden, Estado.CANCELADA, nota='x')
        self.entrar(self.supervisor)
        r = self.client.get(reverse('ordenes:editar', args=[orden.pk]))
        self.assertRedirects(r, reverse('ordenes:detalle', args=[orden.pk]))

    def test_filtros_de_la_lista(self):
        a = self.en_diagnostico()
        self.orden(equipo=self.equipo2, dias=3)
        self.entrar(self.tecnico)
        self.assertEqual(len(self.client.get(reverse('ordenes:lista')).context['filas']), 2)
        self.assertEqual(len(self.client.get(reverse('ordenes:lista'), {'f': 'mias'}).context['filas']), 1)
        self.assertEqual(len(self.client.get(reverse('ordenes:lista'), {'f': 'BORRADOR'}).context['filas']), 1)
        self.assertEqual(len(self.client.get(reverse('ordenes:lista'), {'q': a.numero}).context['filas']), 1)

    def test_tarifas_solo_para_el_administrador(self):
        self.entrar(self.supervisor)
        self.assertEqual(self.client.get(reverse('ordenes:tarifa_lista')).status_code, 403)
        self.client.logout()
        self.entrar(self.admin)
        self.assertEqual(self.client.get(reverse('ordenes:tarifa_lista')).status_code, 200)
        r = self.client.post(reverse('ordenes:tarifa_crear'), {'nombre': 'Especialista', 'valor_hora': '30', 'activa': 'on'})
        self.assertRedirects(r, reverse('ordenes:tarifa_lista'))

    def test_el_kardex_muestra_la_orden_del_consumo(self):
        orden = self.en_reparacion()
        services.consumir_repuesto(orden, self.repuesto, Decimal('1'), self.tecnico)
        self.entrar(self.admin)
        r = self.client.get(reverse('inventario:kardex'))
        self.assertContains(r, orden.numero)

    def test_el_panel_cuenta_las_ordenes_abiertas(self):
        self.orden()
        self.entrar(self.admin)
        r = self.client.get(reverse('panel:inicio'))
        self.assertEqual(r.context['total_ordenes'], 1)
        self.assertContains(r, 'OT-0001')


PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 40
CARPETA_MEDIA = tempfile.mkdtemp(prefix='lezehi_media_')


def foto(nombre='foto.png', contenido=PNG):
    return SimpleUploadedFile(nombre, contenido, content_type='image/png')


@override_settings(MEDIA_ROOT=CARPETA_MEDIA)
class EvidenciasTests(Base):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(CARPETA_MEDIA, ignore_errors=True)

    def entrar(self, usuario):
        self.client.login(username=usuario.username, password=CLAVE)

    def test_guarda_la_foto_con_nombre_aleatorio_y_recuerda_el_original(self):
        orden = self.orden()
        ev = services.agregar_evidencia(orden, foto('mi tractor roto.png'), 'ANTES', 'Llegó así', self.tecnico)
        self.assertEqual(ev.nombre_original, 'mi tractor roto.png')
        self.assertNotIn('tractor', ev.archivo.name)
        self.assertTrue(ev.archivo.name.endswith('.png'))
        self.assertTrue(ev.es_imagen)
        self.assertTrue(Path(ev.archivo.path).exists())

    def test_rechaza_una_extension_no_permitida(self):
        orden = self.orden()
        self.entrar(self.admin)
        r = self.client.post(reverse('ordenes:evidencia_nueva', args=[orden.pk]), {
            'tipo': 'ANTES', 'archivo': SimpleUploadedFile('virus.exe', b'MZ' + b'0' * 30)})
        self.assertContains(r, 'Solo se aceptan fotos')
        self.assertEqual(Evidencia.objects.count(), 0)

    def test_rechaza_un_archivo_cuyo_contenido_no_es_lo_que_dice(self):
        orden = self.orden()
        self.entrar(self.admin)
        r = self.client.post(reverse('ordenes:evidencia_nueva', args=[orden.pk]), {
            'tipo': 'ANTES', 'archivo': foto('falsa.png', b'<script>alert(1)</script>')})
        self.assertContains(r, 'no corresponde a su extensión')
        self.assertEqual(Evidencia.objects.count(), 0)

    def test_rechaza_un_archivo_de_mas_de_5_mb(self):
        orden = self.orden()
        self.entrar(self.admin)
        grande = PNG + b'0' * (5 * 1024 * 1024)
        r = self.client.post(reverse('ordenes:evidencia_nueva', args=[orden.pk]), {
            'tipo': 'ANTES', 'archivo': foto('grande.png', grande)})
        self.assertContains(r, 'el máximo es 5 MB')
        self.assertEqual(Evidencia.objects.count(), 0)

    def test_no_se_agregan_evidencias_a_una_orden_entregada_o_cancelada(self):
        orden = self.finalizada()
        services.registrar_entrega(orden, self.supervisor, 'Carlos', '8-1-1', True)
        with self.assertRaisesMessage(ErrorOrden, 'entregada o cancelada'):
            services.agregar_evidencia(orden, foto(), 'DESPUES', '', self.tecnico)

    def test_quien_puede_subir_evidencias(self):
        orden = self.en_diagnostico()  # tomas está asignado
        url = reverse('ordenes:evidencia_nueva', args=[orden.pk])
        for quien, esperado in ((self.tecnico, 1), (self.supervisor, 2), (self.tecnico2, 2)):
            self.entrar(quien)
            self.client.post(url, {'tipo': 'DURANTE', 'archivo': foto()})
            self.client.logout()
            self.assertEqual(orden.evidencias.count(), esperado)

    def test_el_archivo_solo_se_entrega_con_sesion(self):
        orden = self.orden()
        ev = services.agregar_evidencia(orden, foto(), 'ANTES', '', self.tecnico)
        url = reverse('ordenes:evidencia_archivo', args=[orden.pk, ev.pk])
        sin_sesion = self.client.get(url)
        self.assertEqual(sin_sesion.status_code, 302)
        self.assertIn(reverse('cuentas:login'), sin_sesion['Location'])
        self.entrar(self.tecnico2)  # cualquier rol puede ver
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(b''.join(r.streaming_content), PNG)

    def test_el_archivo_no_se_pide_con_el_id_de_otra_orden(self):
        a, b = self.orden(), self.orden(dias=3)
        ev = services.agregar_evidencia(a, foto(), 'ANTES', '', self.tecnico)
        self.entrar(self.admin)
        self.assertEqual(self.client.get(reverse('ordenes:evidencia_archivo', args=[b.pk, ev.pk])).status_code, 404)

    def test_quitar_la_evidencia_borra_el_archivo_del_disco(self):
        orden = self.orden()
        ev = services.agregar_evidencia(orden, foto(), 'ANTES', '', self.tecnico)
        ruta = Path(ev.archivo.path)
        self.entrar(self.supervisor)
        self.client.post(reverse('ordenes:evidencia_eliminar', args=[orden.pk, ev.pk]))
        self.assertEqual(Evidencia.objects.count(), 0)
        self.assertFalse(ruta.exists())

    def test_la_ficha_muestra_las_evidencias(self):
        orden = self.orden()
        services.agregar_evidencia(orden, foto(), 'ANTES', 'Golpe en el capó', self.tecnico)
        self.entrar(self.supervisor)
        r = self.client.get(reverse('ordenes:detalle', args=[orden.pk]))
        self.assertContains(r, 'Golpe en el capó')
        self.assertContains(r, 'Antes de reparar')


class CierreTecnicoTests(Base):
    def test_no_se_finaliza_sin_cierre_tecnico(self):
        orden = self.en_prueba()
        with self.assertRaisesMessage(ErrorOrden, 'Registra el cierre técnico'):
            services.cambiar_estado(orden, Estado.FINALIZADA)

    def test_no_se_finaliza_si_la_prueba_no_fue_satisfactoria(self):
        orden = self.en_prueba()
        self.cerrar(orden, pruebas_ok=False)
        with self.assertRaisesMessage(ErrorOrden, 'no fue satisfactoria'):
            services.cambiar_estado(orden, Estado.FINALIZADA)

    def test_con_cierre_satisfactorio_se_finaliza(self):
        orden = self.finalizada()
        self.assertEqual(orden.estado, Estado.FINALIZADA)
        self.assertTrue(orden.cierre_listo)
        self.assertEqual(orden.cierre.cerrado_por, self.tecnico)

    def test_el_cierre_depende_del_diagnostico_completo(self):
        orden = self.en_prueba()
        orden.diagnostico = ''
        orden.save()
        with self.assertRaisesMessage(ErrorOrden, 'diagnóstico está incompleto'):
            self.cerrar(orden)

    def test_el_cierre_solo_se_registra_en_prueba(self):
        orden = self.en_reparacion()
        with self.assertRaisesMessage(ErrorOrden, '«En prueba»'):
            self.cerrar(orden)

    def test_exige_trabajo_y_resultado(self):
        orden = self.en_prueba()
        with self.assertRaisesMessage(ErrorOrden, 'Describe el trabajo realizado'):
            services.registrar_cierre(orden, self.tecnico, ' ', 'ok', True)

    def test_corregir_el_cierre_no_crea_otro(self):
        orden = self.en_prueba()
        self.cerrar(orden, pruebas_ok=False)
        self.cerrar(orden, pruebas_ok=True)
        self.assertEqual(CierreTecnico.objects.filter(orden=orden).count(), 1)
        self.assertTrue(CierreTecnico.objects.get(orden=orden).pruebas_ok)

    def test_si_la_prueba_falla_el_cierre_anterior_deja_de_valer(self):
        orden = self.en_prueba()
        self.cerrar(orden)
        services.cambiar_estado(orden, Estado.EN_REPARACION)
        self.assertFalse(CierreTecnico.objects.get(orden=orden).pruebas_ok)
        services.cambiar_estado(orden, Estado.EN_PRUEBA)
        with self.assertRaisesMessage(ErrorOrden, 'no fue satisfactoria'):
            services.cambiar_estado(orden, Estado.FINALIZADA)

    def test_pantalla_el_tecnico_asignado_registra_el_cierre(self):
        orden = self.en_prueba()
        self.client.login(username=self.tecnico.username, password=CLAVE)
        r = self.client.post(reverse('ordenes:cierre', args=[orden.pk]), {
            'trabajo_realizado': 'Se cambió la bomba', 'resultado_pruebas': 'Sin fugas', 'pruebas_ok': 'on'})
        self.assertRedirects(r, reverse('ordenes:detalle', args=[orden.pk]))
        self.assertTrue(orden.cierre_listo)

    def test_pantalla_otro_tecnico_no_puede(self):
        orden = self.en_prueba()
        self.client.login(username=self.tecnico2.username, password=CLAVE)
        self.client.post(reverse('ordenes:cierre', args=[orden.pk]), {
            'trabajo_realizado': 'x', 'resultado_pruebas': 'y', 'pruebas_ok': 'on'})
        self.assertFalse(CierreTecnico.objects.filter(orden=orden).exists())


class EntregaTests(Base):
    def test_no_se_entrega_sin_acta(self):
        orden = self.finalizada()
        with self.assertRaisesMessage(ErrorOrden, 'acta de entrega'):
            services.cambiar_estado(orden, Estado.ENTREGADA)

    def test_la_entrega_guarda_el_acta_y_el_total_del_momento(self):
        orden = self.en_prueba()
        services.registrar_horas(orden, self.tecnico, 'Cambio de bomba', Decimal('2'), self.tarifa)
        self.cerrar(orden)
        services.cambiar_estado(orden, Estado.FINALIZADA)
        services.registrar_entrega(orden, self.supervisor, 'Carlos Mendoza', '8-123-456', True, 'Todo bien')
        orden.refresh_from_db()
        acta = orden.acta_entrega
        self.assertEqual((orden.estado, acta.recibido_por, acta.total_cobrado, acta.entregada_por),
                         (Estado.ENTREGADA, 'Carlos Mendoza', Decimal('30.00'), self.supervisor))
        self.assertIsNotNone(orden.fecha_entrega)
        self.assertEqual(orden.cambios.first().estado_nuevo, Estado.ENTREGADA)

    def test_solo_se_entrega_una_orden_finalizada(self):
        with self.assertRaisesMessage(ErrorOrden, 'finalizada'):
            services.registrar_entrega(self.en_prueba(), self.supervisor, 'Carlos', '8-1-1', True)

    def test_exige_nombre_y_documento_de_quien_recibe(self):
        orden = self.finalizada()
        with self.assertRaisesMessage(ErrorOrden, 'nombre y el documento'):
            services.registrar_entrega(orden, self.supervisor, 'Carlos', ' ', True)

    def test_si_no_esta_conforme_exige_la_observacion(self):
        orden = self.finalizada()
        with self.assertRaisesMessage(ErrorOrden, 'no está conforme'):
            services.registrar_entrega(orden, self.supervisor, 'Carlos', '8-1-1', False)
        services.registrar_entrega(orden, self.supervisor, 'Carlos', '8-1-1', False, 'Quedó una mancha')
        self.assertFalse(orden.acta_entrega.conforme)

    def test_no_se_entrega_dos_veces(self):
        orden = self.finalizada()
        services.registrar_entrega(orden, self.supervisor, 'Carlos', '8-1-1', True)
        with self.assertRaises(ErrorOrden):
            services.registrar_entrega(orden, self.supervisor, 'Carlos', '8-1-1', True)
        self.assertEqual(Entrega.objects.filter(orden=orden).count(), 1)

    def test_pantalla_entregar_abre_el_acta_y_la_guarda(self):
        orden = self.finalizada()
        self.client.login(username=self.supervisor.username, password=CLAVE)
        r = self.client.post(reverse('ordenes:estado', args=[orden.pk]), {'estado': 'ENTREGADA'})
        self.assertRedirects(r, reverse('ordenes:entregar', args=[orden.pk]))
        r = self.client.post(reverse('ordenes:entregar', args=[orden.pk]), {
            'recibido_por': 'Carlos Mendoza', 'documento_recibe': '8-123-456', 'conforme': 'on'})
        self.assertRedirects(r, reverse('ordenes:detalle', args=[orden.pk]))
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Estado.ENTREGADA)

    def test_el_tecnico_no_entrega(self):
        orden = self.finalizada()
        self.client.login(username=self.tecnico.username, password=CLAVE)
        r = self.client.post(reverse('ordenes:entregar', args=[orden.pk]), {
            'recibido_por': 'Carlos', 'documento_recibe': '8-1-1', 'conforme': 'on'})
        self.assertEqual(r.status_code, 403)
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Estado.FINALIZADA)

    def test_acta_imprimible_solo_si_ya_se_entrego(self):
        orden = self.finalizada()
        self.client.login(username=self.supervisor.username, password=CLAVE)
        url = reverse('ordenes:acta', args=[orden.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        services.registrar_entrega(orden, self.supervisor, 'Carlos Mendoza', '8-123-456', True)
        r = self.client.get(url)
        self.assertContains(r, 'Acta de entrega')
        self.assertContains(r, 'Carlos Mendoza')


class PdfTests(Base):
    def test_pdf_de_la_orden_y_de_la_cotizacion(self):
        orden = self.en_reparacion()
        services.registrar_horas(orden, self.tecnico, 'Cambio de bomba', Decimal('2'), self.tarifa)
        self.client.login(username=self.admin.username, password=CLAVE)
        r = self.client.get(reverse('ordenes:pdf', args=[orden.pk]))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'application/pdf')
        self.assertTrue(r.content.startswith(b'%PDF'))
        self.assertIn(f'{orden.numero}.pdf', r['Content-Disposition'])
        cot = orden.cotizaciones.first()
        r = self.client.get(reverse('ordenes:cotizacion_pdf', args=[orden.pk, cot.pk]))
        self.assertTrue(r.content.startswith(b'%PDF'))

    def test_pdf_requiere_sesion_y_la_cotizacion_debe_ser_de_la_orden(self):
        orden = self.en_reparacion()
        otra = self.orden(equipo=self.equipo2, dias=4)
        cot = orden.cotizaciones.first()
        self.assertEqual(self.client.get(reverse('ordenes:pdf', args=[orden.pk])).status_code, 302)
        self.client.login(username=self.admin.username, password=CLAVE)
        self.assertEqual(self.client.get(reverse('ordenes:cotizacion_pdf', args=[otra.pk, cot.pk])).status_code, 404)

    def test_acta_en_pdf_solo_si_ya_se_entrego(self):
        orden = self.finalizada()
        self.client.login(username=self.supervisor.username, password=CLAVE)
        url = reverse('ordenes:acta_pdf', args=[orden.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        services.registrar_entrega(orden, self.supervisor, 'Carlos Mendoza', '8-123-456', True)
        r = self.client.get(url)
        self.assertEqual(r['Content-Type'], 'application/pdf')
        self.assertTrue(r.content.startswith(b'%PDF'))
        self.assertIn(f'Acta_{orden.numero}.pdf', r['Content-Disposition'])
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)
