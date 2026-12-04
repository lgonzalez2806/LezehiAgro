"""Pruebas de la auditoría: quién hizo qué, cuándo y qué cambió (trazabilidad general)."""
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from cuentas.permisos import ADMIN, SUPERVISOR, TECNICO
from ordenes import services
from ordenes.models import OrdenTrabajo, Tarifa
from ordenes.tests import Base, CLAVE, usuario

from .models import Registro


class SenalesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = usuario('ana', ADMIN)
        Registro.objects.all().delete()  # solo interesa lo que ocurre en cada prueba

    def entrar(self):
        self.client.login(username='ana', password=CLAVE)
        Registro.objects.all().delete()  # el inicio de sesión se prueba aparte

    def test_crear_desde_la_pantalla_guarda_quien_cuando_y_desde_donde(self):
        self.entrar()
        self.client.post(reverse('ordenes:tarifa_crear'), {'nombre': 'Especial', 'valor_hora': '25.00', 'activa': 'on'})
        r = Registro.objects.get(accion=Registro.Accion.CREAR)
        self.assertEqual((r.usuario, r.usuario_texto, r.modelo, r.objeto_texto),
                         (self.admin, 'ana', 'Tarifa de mano de obra', 'Especial (25.00/h)'))
        self.assertEqual(r.ip, '127.0.0.1')
        self.assertEqual(r.cambios['Valor por hora'], ['', '25.00'])
        self.assertIsNotNone(r.fecha)

    def test_editar_guarda_solo_lo_que_cambio_con_el_valor_anterior(self):
        tarifa = Tarifa.objects.create(nombre='General', valor_hora=Decimal('15.00'))
        self.entrar()
        self.client.post(reverse('ordenes:tarifa_editar', args=[tarifa.pk]),
                         {'nombre': 'General', 'valor_hora': '20.00', 'activa': 'on'})
        r = Registro.objects.get(accion=Registro.Accion.EDITAR)
        self.assertEqual(r.cambios, {'Valor por hora': ['15.00', '20.00']})

    def test_guardar_sin_cambios_no_deja_rastro(self):
        tarifa = Tarifa.objects.create(nombre='General', valor_hora=Decimal('15.00'))
        Registro.objects.all().delete()
        tarifa.save()
        self.assertEqual(Registro.objects.count(), 0)

    def test_eliminar_guarda_los_valores_que_tenia(self):
        tarifa = Tarifa.objects.create(nombre='General', valor_hora=Decimal('15.00'))
        Registro.objects.all().delete()
        tarifa.delete()
        r = Registro.objects.get()
        self.assertEqual((r.accion, r.usuario_texto), (Registro.Accion.ELIMINAR, 'sistema'))
        self.assertEqual(r.cambios['Nombre'], ['General', ''])

    def test_nunca_se_guarda_la_contrasena(self):
        usuario_nuevo = usuario('beto', TECNICO)
        usuario_nuevo.set_password('Otra-Clave-456')
        usuario_nuevo.first_name = 'Beto'
        usuario_nuevo.save()
        for r in Registro.objects.filter(objeto_texto='beto'):
            textos = ' '.join(f'{c} {a} {d}' for c, (a, d) in r.cambios.items())
            self.assertNotIn('pbkdf2', textos)
            self.assertNotIn('Otra-Clave', textos)
            self.assertNotIn('Contraseña', r.cambios)
            self.assertNotIn('Password', r.cambios)

    def test_inicio_y_cierre_de_sesion(self):
        self.client.post(reverse('cuentas:login'), {'username': 'ana', 'password': CLAVE})
        self.client.post(reverse('cuentas:logout'))
        self.assertEqual(list(Registro.objects.order_by('id').values_list('accion', 'usuario_texto')),
                         [('ACCESO', 'ana'), ('SALIDA', 'ana')])

    def test_el_intento_fallido_guarda_el_usuario_pero_no_la_clave(self):
        self.client.post(reverse('cuentas:login'), {'username': 'ana', 'password': 'clave-equivocada'})
        r = Registro.objects.get()
        self.assertEqual((r.accion, r.objeto_texto), (Registro.Accion.ACCESO_FALLIDO, 'ana'))
        self.assertNotIn('equivocada', str(r.cambios) + r.objeto_texto + r.usuario_texto)

    def test_la_bitacora_no_se_audita_a_si_misma(self):
        Registro.objects.create(accion=Registro.Accion.ACCESO, usuario_texto='x')
        self.assertEqual(Registro.objects.count(), 1)


class TrazabilidadDeLaOrdenTests(Base):
    """Todo lo que pasa en una orden queda ligado a su número (OT-0001)."""

    def test_los_cambios_de_la_orden_y_sus_partes_comparten_la_referencia(self):
        orden = self.en_prueba()
        self.cerrar(orden)
        services.consumir_repuesto(orden, self.repuesto, Decimal('1'), self.tecnico)
        modelos = set(Registro.objects.filter(referencia=orden.numero).values_list('modelo', flat=True))
        for esperado in ('Orden de trabajo', 'Asignación de técnico', 'Cotización', 'Cambio de estado',
                         'Cierre técnico', 'Consumo de repuesto'):
            self.assertIn(esperado, modelos)

    def test_el_cambio_de_estado_queda_con_el_valor_anterior_y_el_nuevo(self):
        orden = self.en_diagnostico()
        r = Registro.objects.filter(referencia=orden.numero, modelo='Orden de trabajo',
                                    accion=Registro.Accion.EDITAR).first()
        self.assertEqual(r.cambios['Estado'], ['ASIGNADA', 'EN_DIAGNOSTICO'])

    def test_pantalla_filtra_por_referencia(self):
        a, b = self.en_diagnostico(), self.orden(dias=4)
        self.client.login(username=self.supervisor.username, password=CLAVE)
        r = self.client.get(reverse('auditoria:lista'), {'ref': a.numero})
        self.assertContains(r, a.numero)
        self.assertNotContains(r, b.numero)

    def test_la_ficha_de_la_orden_enlaza_la_trazabilidad(self):
        orden = self.orden()
        self.client.login(username=self.supervisor.username, password=CLAVE)
        r = self.client.get(reverse('ordenes:detalle', args=[orden.pk]))
        self.assertContains(r, f"{reverse('auditoria:lista')}?ref={orden.numero}")


class PantallasYPermisosTests(Base):
    def test_solo_administrador_y_supervisor_consultan(self):
        url = reverse('auditoria:lista')
        self.assertEqual(self.client.get(url).status_code, 302)  # sin sesión
        self.client.login(username=self.tecnico.username, password=CLAVE)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.logout()
        for quien in (self.admin, self.supervisor):
            self.client.login(username=quien.username, password=CLAVE)
            self.assertEqual(self.client.get(url).status_code, 200)
            self.client.logout()

    def test_detalle_muestra_antes_y_despues(self):
        orden = self.en_diagnostico()
        r_estado = Registro.objects.filter(referencia=orden.numero, modelo='Orden de trabajo',
                                           accion=Registro.Accion.EDITAR).first()
        self.client.login(username=self.admin.username, password=CLAVE)
        r = self.client.get(reverse('auditoria:detalle', args=[r_estado.pk]))
        self.assertContains(r, 'ASIGNADA')
        self.assertContains(r, 'EN_DIAGNOSTICO')

    def test_filtros_por_accion_y_texto(self):
        self.en_diagnostico()
        self.client.login(username=self.admin.username, password=CLAVE)
        r = self.client.get(reverse('auditoria:lista'), {'accion': 'ELIMINAR'})
        self.assertContains(r, 'No hay registros con esos filtros')
        r = self.client.get(reverse('auditoria:lista'), {'q': 'tomas'})
        self.assertContains(r, 'OT-0001')

    def test_nadie_puede_alterar_la_bitacora_desde_el_administrador(self):
        from django.contrib import admin as admin_django
        modelo_admin = admin_django.site._registry[Registro]
        self.assertFalse(modelo_admin.has_add_permission(None))
        self.assertFalse(modelo_admin.has_change_permission(None))
        self.assertFalse(modelo_admin.has_delete_permission(None))
