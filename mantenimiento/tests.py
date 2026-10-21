"""Pruebas del plan de mantenimiento preventivo (por fecha)."""
from datetime import date, timedelta

from django.apps import apps
from django.test import TestCase
from django.urls import NoReverseMatch, reverse

from clientes.models import Cliente
from equipos.models import Equipo

from .forms import PlanForm
from .models import PlanMantenimiento

Estado = PlanMantenimiento.Estado


class Base(TestCase):
    def setUp(self):
        cliente = Cliente.objects.create(nombre='Finca A', documento='1-1', telefono='6000')
        self.equipo = Equipo.objects.create(
            cliente=cliente, codigo_interno='TR-1', numero_serie='S1', marca='JD', modelo='X',
            anio=2020)

    def plan(self, dias=30, hace=0, **kwargs):
        """Plan que se repite cada `dias` días y cuyo último mantenimiento fue hace `hace` días."""
        datos = dict(equipo=self.equipo, servicio='Aceite', intervalo_dias=dias,
                     ultima_fecha=date.today() - timedelta(days=hace))
        datos.update(kwargs)
        return PlanMantenimiento.objects.create(**datos)


class PlanTests(Base):
    def test_vencido_cuando_ya_paso_la_fecha(self):
        self.assertEqual(self.plan(dias=30, hace=40).estado, Estado.VENCIDO)

    def test_hoy_es_proximo_no_vencido(self):
        self.assertEqual(self.plan(dias=30, hace=30).estado, Estado.PROXIMO)

    def test_proximo_dentro_del_aviso(self):
        self.assertEqual(self.plan(dias=30, hace=20).estado, Estado.PROXIMO)  # faltan 10 <= aviso 15

    def test_al_dia(self):
        self.assertEqual(self.plan(dias=90, hace=0).estado, Estado.AL_DIA)

    def test_inactivo(self):
        self.assertEqual(self.plan(dias=30, hace=40, activo=False).estado, Estado.INACTIVO)

    def test_proxima_fecha_y_texto(self):
        p = self.plan(dias=30, hace=10)
        self.assertEqual(p.proxima_fecha, date.today() + timedelta(days=20))
        self.assertEqual(p.proximo_texto, p.proxima_fecha.strftime('%d/%m/%Y'))

    def test_actualizar_la_ultima_fecha_reinicia_el_plan(self):
        p = self.plan(dias=90, hace=100)
        self.assertEqual(p.estado, Estado.VENCIDO)
        form = PlanForm({'equipo': self.equipo.pk, 'servicio': p.servicio, 'intervalo_dias': 90,
                         'ultima_fecha': date.today().isoformat(), 'aviso_dias': 15,
                         'activo': 'on'}, instance=p)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        p.refresh_from_db()
        self.assertEqual(p.estado, Estado.AL_DIA)


class SinServiciosNiHistorialTests(TestCase):
    """El módulo Mantenimiento solo conserva el plan preventivo."""

    def test_los_modelos_de_servicios_e_historial_ya_no_existen(self):
        for nombre in ('Servicio', 'ServicioRepuesto', 'HistorialEquipo'):
            with self.assertRaises(LookupError):
                apps.get_model('mantenimiento', nombre)

    def test_las_rutas_de_servicios_e_historial_ya_no_existen(self):
        for nombre in ('servicio_lista', 'servicio_crear', 'historial_lista'):
            with self.assertRaises(NoReverseMatch):
                reverse(f'mantenimiento:{nombre}')

    def test_el_kardex_ya_no_guarda_servicio(self):
        from inventario.models import Kardex
        self.assertNotIn('servicio', [campo.name for campo in Kardex._meta.get_fields()])
