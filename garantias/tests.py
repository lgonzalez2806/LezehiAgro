"""Pruebas de garantías: vigencia, equipo cubierto, fechas y condiciones."""
from datetime import date, timedelta

from django.test import TestCase

from clientes.models import Cliente
from equipos.models import Equipo

from .forms import GarantiaForm
from .models import Garantia
from .services import verificar_garantia

HOY = date.today()


class GarantiaTests(TestCase):
    def setUp(self):
        cliente = Cliente.objects.create(nombre='Finca A', documento='1-1', telefono='6000')
        self.equipo = Equipo.objects.create(cliente=cliente, codigo_interno='TR-1', numero_serie='S1',
                                            marca='JD', modelo='X', anio=2020)
        self.otro = Equipo.objects.create(cliente=cliente, codigo_interno='TR-2', numero_serie='S2',
                                          marca='JD', modelo='X', anio=2020)

    def garantia(self, **extra):
        datos = dict(equipo=self.equipo, referencia='F-1', fecha_inicio=HOY - timedelta(days=30),
                     fecha_fin=HOY + timedelta(days=30), condiciones='Cubre motor.')
        datos.update(extra)
        return Garantia.objects.create(**datos)

    # ---- verificar_garantia ----
    def test_garantia_correcta_no_tiene_problemas(self):
        self.assertEqual(verificar_garantia(self.garantia(), self.equipo, HOY), [])

    def test_equipo_no_cubierto(self):
        problemas = verificar_garantia(self.garantia(), self.otro, HOY)
        self.assertEqual(len(problemas), 1)
        self.assertIn('no cubre', problemas[0])

    def test_garantia_inactiva(self):
        self.assertIn('anulada', verificar_garantia(self.garantia(activa=False), self.equipo, HOY)[0])

    def test_fecha_antes_del_inicio(self):
        g = self.garantia(fecha_inicio=HOY + timedelta(days=5))
        self.assertIn('inicia', verificar_garantia(g, self.equipo, HOY)[0])

    def test_fecha_despues_del_fin(self):
        g = self.garantia(fecha_fin=HOY - timedelta(days=1))
        self.assertIn('venció', verificar_garantia(g, self.equipo, HOY)[0])

    def test_los_limites_de_la_vigencia_son_inclusivos(self):
        g = self.garantia(fecha_inicio=HOY, fecha_fin=HOY)
        self.assertEqual(verificar_garantia(g, self.equipo, HOY), [])

    def test_sin_condiciones_registradas(self):
        g = self.garantia(condiciones='   ')
        self.assertIn('condiciones', verificar_garantia(g, self.equipo, HOY)[0])

    def test_se_acumulan_varios_problemas(self):
        g = self.garantia(activa=False, fecha_fin=HOY - timedelta(days=1), condiciones='')
        self.assertEqual(len(verificar_garantia(g, self.otro, HOY)), 4)

    # ---- estado y formulario ----
    def test_estado_calculado(self):
        self.assertEqual(self.garantia().estado, Garantia.Estado.VIGENTE)
        self.assertEqual(self.garantia(fecha_fin=HOY - timedelta(days=1)).estado, Garantia.Estado.VENCIDA)
        self.assertEqual(self.garantia(fecha_inicio=HOY + timedelta(days=1)).estado, Garantia.Estado.POR_INICIAR)
        self.assertEqual(self.garantia(activa=False).estado, Garantia.Estado.INACTIVA)

    def datos_form(self, **extra):
        datos = {'equipo': self.equipo.pk, 'referencia': 'F-9', 'fecha_inicio': HOY.isoformat(),
                 'fecha_fin': (HOY + timedelta(days=365)).isoformat(), 'condiciones': 'Cubre todo.',
                 'activa': 'on'}
        datos.update(extra)
        return datos

    def test_formulario_valido(self):
        form = GarantiaForm(self.datos_form())
        self.assertTrue(form.is_valid(), form.errors)

    def test_formulario_rechaza_fin_anterior_al_inicio(self):
        form = GarantiaForm(self.datos_form(fecha_fin=(HOY - timedelta(days=1)).isoformat()))
        self.assertFalse(form.is_valid())
        self.assertIn('fecha_fin', form.errors)

    def test_formulario_exige_condiciones(self):
        form = GarantiaForm(self.datos_form(condiciones='   '))
        self.assertFalse(form.is_valid())
        self.assertIn('condiciones', form.errors)
