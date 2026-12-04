"""Pruebas de los reportes: métricas del taller, costos, filtros por fecha y exportación a CSV."""
from datetime import timedelta
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone

import ordenes.tests as base
from garantias.models import Garantia
from ordenes import services
from ordenes.models import OrdenTrabajo

from . import services as reportes

Estado = OrdenTrabajo.Estado
CLAVE = base.CLAVE


class MetricasTests(base.Base):
    def rango_de_hoy(self):
        hoy = timezone.localdate()
        return hoy, hoy

    def orden_cobrada(self):
        """Finalizada con 2 h × 15 = 30 de mano de obra, 2 repuestos × 12 = 24 y 5 de otros cargos."""
        orden = self.en_prueba()
        services.registrar_horas(orden, self.tecnico, 'Cambio de bomba', Decimal('2'), self.tarifa)
        services.consumir_repuesto(orden, self.repuesto, Decimal('2'), self.tecnico)
        services.agregar_cargo(orden, 'Transporte', Decimal('5'))
        self.cerrar(orden)
        services.cambiar_estado(orden, Estado.FINALIZADA, self.tecnico)
        return orden

    def test_cuenta_las_ordenes_del_periodo(self):
        self.orden_cobrada()
        self.orden(dias=5)
        m = reportes.metricas(*self.rango_de_hoy())
        self.assertEqual((m['creadas'], m['finalizadas'], m['entregadas'], m['canceladas']), (2, 1, 0, 0))
        self.assertEqual(dict(m['por_estado'])['Finalizada'], 1)
        self.assertEqual(dict(m['por_estado'])['Borrador'], 1)

    def test_costos_de_las_ordenes_finalizadas(self):
        self.orden_cobrada()
        c = reportes.metricas(*self.rango_de_hoy())['costos']
        self.assertEqual((c['mano_obra'], c['repuestos'], c['otros'], c['total'], c['a_cobrar']),
                         (Decimal('30.00'), Decimal('24.00'), Decimal('5.00'), Decimal('59.00'), Decimal('59.00')))
        self.assertEqual(c['repuestos_costo'], Decimal('20.00'))
        self.assertEqual(c['margen_repuestos'], Decimal('4.00'))
        self.assertEqual(c['garantia'], Decimal('0.00'))

    def test_la_reparacion_en_garantia_se_trabaja_pero_no_se_cobra(self):
        garantia = Garantia.objects.create(equipo=self.equipo2, fecha_inicio=base.HOY - timedelta(days=30),
                                           fecha_fin=base.HOY + timedelta(days=300), condiciones='Defectos de fábrica')
        orden = self.en_diagnostico(equipo=self.equipo2, dias=3, tipo_cobertura='GARANTIA',
                                    garantia=garantia, garantia_condiciones_ok=True)
        self.diagnosticar(orden)
        services.cambiar_estado(orden, Estado.EN_REPARACION)
        services.registrar_horas(orden, self.tecnico, 'Reparación', Decimal('1'), self.tarifa)
        services.cambiar_estado(orden, Estado.EN_PRUEBA)
        self.cerrar(orden)
        services.cambiar_estado(orden, Estado.FINALIZADA)
        c = reportes.metricas(*self.rango_de_hoy())['costos']
        self.assertEqual((c['total'], c['a_cobrar'], c['garantia']),
                         (Decimal('15.00'), Decimal('0.00'), Decimal('15.00')))

    def test_dias_promedio_de_reparacion(self):
        self.orden_cobrada()
        self.assertEqual(reportes.metricas(*self.rango_de_hoy())['dias_promedio'], 0.0)
        OrdenTrabajo.objects.update(fecha_ingreso=base.HOY - timedelta(days=4))
        self.assertEqual(reportes.metricas(*self.rango_de_hoy())['dias_promedio'], 4.0)

    def test_horas_por_tecnico_y_repuestos_mas_usados(self):
        self.orden_cobrada()
        m = reportes.metricas(*self.rango_de_hoy())
        self.assertEqual((m['por_tecnico'][0]['nombre'], m['por_tecnico'][0]['total_horas'],
                          m['por_tecnico'][0]['total_importe']), ('Tomas', Decimal('2.00'), Decimal('30.00')))
        self.assertEqual((m['top_repuestos'][0]['repuesto__codigo'], m['top_repuestos'][0]['cantidad']),
                         ('R1', Decimal('2.00')))

    def test_un_repuesto_devuelto_no_cuenta_como_usado(self):
        orden = self.en_prueba()
        consumo = services.consumir_repuesto(orden, self.repuesto, Decimal('3'), self.tecnico)
        services.devolver_repuesto(consumo, self.tecnico)
        self.assertEqual(reportes.metricas(*self.rango_de_hoy())['top_repuestos'], [])

    def test_tasa_de_aprobacion_de_cotizaciones(self):
        self.en_reparacion()
        c = reportes.metricas(*self.rango_de_hoy())['cotizaciones']
        self.assertEqual((c['emitidas'], c['aprobadas'], c['rechazadas'], c['tasa_aprobacion']), (1, 1, 0, 100))

    def test_otro_periodo_no_mezcla_datos(self):
        self.orden_cobrada()
        hoy = timezone.localdate()
        m = reportes.metricas(hoy - timedelta(days=60), hoy - timedelta(days=30))
        self.assertEqual((m['creadas'], m['finalizadas'], m['dias_promedio'], m['costos']['total']),
                         (0, 0, None, Decimal('0.00')))

    def test_equipos_con_mas_ordenes(self):
        self.orden()
        self.orden(dias=3)
        self.orden(equipo=self.equipo2, dias=5)
        m = reportes.metricas(*self.rango_de_hoy())
        self.assertEqual((m['top_equipos'][0]['equipo__codigo_interno'], m['top_equipos'][0]['n']), ('TR-1', 2))


class PantallasYCsvTests(base.Base):
    def test_solo_administrador_y_supervisor(self):
        for nombre in ('reportes:resumen', 'reportes:ordenes_csv'):
            url = reverse(nombre)
            self.assertEqual(self.client.get(url).status_code, 302)
            self.client.login(username=self.tecnico.username, password=CLAVE)
            self.assertEqual(self.client.get(url).status_code, 403)
            self.client.logout()
            self.client.login(username=self.supervisor.username, password=CLAVE)
            self.assertEqual(self.client.get(url).status_code, 200)
            self.client.logout()

    def test_el_resumen_se_muestra_y_acepta_fechas_invertidas(self):
        self.orden()
        self.client.login(username=self.admin.username, password=CLAVE)
        r = self.client.get(reverse('reportes:resumen'), {'desde': '2099-12-31', 'hasta': '2000-01-01'})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Reportes del taller')
        self.assertEqual(r.context['m']['desde'].year, 2000)

    def test_las_fechas_invalidas_se_ignoran(self):
        self.client.login(username=self.admin.username, password=CLAVE)
        self.assertEqual(self.client.get(reverse('reportes:resumen'), {'desde': 'basura'}).status_code, 200)

    def test_csv_trae_una_fila_por_orden_con_sus_costos(self):
        orden = self.en_prueba()
        services.registrar_horas(orden, self.tecnico, 'Cambio', Decimal('2'), self.tarifa)
        self.client.login(username=self.admin.username, password=CLAVE)
        r = self.client.get(reverse('reportes:ordenes_csv'))
        self.assertEqual(r['Content-Type'], 'text/csv; charset=utf-8')
        self.assertIn('attachment; filename="ordenes_', r['Content-Disposition'])
        lineas = r.content.decode('utf-8-sig').strip().splitlines()
        self.assertEqual(lineas[0].split(';')[0:3], ['Orden', 'Equipo', 'Cliente'])
        self.assertEqual(len(lineas), 2)
        self.assertIn('OT-0001;TR-1;Finca A;En prueba', lineas[1])
        self.assertTrue(lineas[1].endswith('30.00;0.00;0.00;30.00;30.00'))

    def test_el_csv_neutraliza_las_formulas(self):
        self.assertEqual(reportes._celda('=HYPERLINK("http://malo")'), '\'=HYPERLINK("http://malo")')
        for texto in ('+1', '-1', '@suma'):
            self.assertTrue(reportes._celda(texto).startswith("'"))
        self.assertEqual(reportes._celda('Finca A'), 'Finca A')
        self.assertEqual(reportes._celda(None), '')


class ReportePdfTests(base.Base):
    def test_pdf_del_reporte_solo_para_administrador_y_supervisor(self):
        url = reverse('reportes:resumen_pdf')
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.login(username=self.tecnico.username, password=CLAVE)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.logout()
        self.client.login(username=self.supervisor.username, password=CLAVE)
        r = self.client.get(url, {'desde': '2000-01-01', 'hasta': '2099-12-31'})
        self.assertEqual(r['Content-Type'], 'application/pdf')
        self.assertTrue(r.content.startswith(b'%PDF'))
