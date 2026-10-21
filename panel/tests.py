"""Prueba de humo: carga los datos de ejemplo y abre todas las pantallas como Administrador."""
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from clientes.models import Cliente
from equipos.models import Equipo
from inventario.models import Repuesto
from mantenimiento.models import PlanMantenimiento

CLAVE = 'Clave-Segura-123'


class PantallasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', '--password', CLAVE, verbosity=0)

    def test_seed_es_idempotente(self):
        total = (Cliente.objects.count(), Equipo.objects.count(), PlanMantenimiento.objects.count())
        call_command('seed_demo', '--password', CLAVE, verbosity=0)
        self.assertEqual(total, (Cliente.objects.count(), Equipo.objects.count(), PlanMantenimiento.objects.count()))

    def test_todas_las_pantallas_cargan(self):
        self.client.login(username='admin_demo', password=CLAVE)
        cliente, equipo = Cliente.objects.first(), Equipo.objects.first()
        plan = PlanMantenimiento.objects.first()
        repuesto = Repuesto.objects.first()
        urls = [
            reverse('panel:inicio'),
            reverse('cuentas:perfil'), reverse('cuentas:cambiar_clave'),
            reverse('cuentas:usuario_lista'), reverse('cuentas:usuario_crear'),
            reverse('clientes:lista'), reverse('clientes:crear'),
            reverse('clientes:detalle', args=[cliente.pk]), reverse('clientes:editar', args=[cliente.pk]),
            reverse('equipos:lista'), reverse('equipos:crear'),
            reverse('equipos:detalle', args=[equipo.pk]), reverse('equipos:editar', args=[equipo.pk]),
            reverse('mantenimiento:plan_lista'), reverse('mantenimiento:plan_crear'),
            reverse('mantenimiento:plan_editar', args=[plan.pk]),
            reverse('inventario:lista'), reverse('inventario:crear'), reverse('inventario:kardex'),
            reverse('inventario:detalle', args=[repuesto.pk]), reverse('inventario:editar', args=[repuesto.pk]),
            reverse('inventario:movimiento', args=[repuesto.pk]),
            reverse('mantenimiento:plan_crear') + f'?equipo={equipo.pk}',
            reverse('inventario:lista') + '?f=bajo&q=filtro',
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_alta_de_cliente_y_equipo_por_formulario(self):
        self.client.login(username='supervisor_demo', password=CLAVE)
        r = self.client.post(reverse('clientes:crear'), {
            'tipo': 'NATURAL', 'nombre': 'Pedro Pérez', 'documento': '9-999-999',
            'telefono': '6999-0000', 'activo': 'on'})
        cliente = Cliente.objects.get(documento='9-999-999')
        self.assertRedirects(r, reverse('clientes:detalle', args=[cliente.pk]))
        r = self.client.post(reverse('equipos:crear'), {
            'cliente': cliente.pk, 'numero_serie': 'sn-099x',
            'tipo': 'TRACTOR', 'marca': 'Kubota', 'modelo': 'M7', 'anio': 2022,
            'estado': 'OPERATIVO'})
        self.assertEqual(r.status_code, 302)
        equipo = Equipo.objects.get(cliente=cliente)
        self.assertRegex(equipo.codigo_interno, r'^EQ-\d{4}$')   # generado solo
        self.assertEqual(equipo.numero_serie, 'SN-099X')         # guardada en mayúsculas

    def test_crear_usuario_desde_la_app(self):
        self.client.login(username='admin_demo', password=CLAVE)
        from cuentas.models import Rol, Usuario
        r = self.client.post(reverse('cuentas:usuario_crear'), {
            'username': 'nuevo', 'first_name': 'N', 'last_name': 'U', 'email': 'nuevo@x.com',
            'telefono': '', 'rol': Rol.objects.get(codigo='TECNICO').pk,
            'password1': 'Otra-Clave-9876', 'password2': 'Otra-Clave-9876'})
        self.assertRedirects(r, reverse('cuentas:usuario_lista'))
        self.assertEqual(Usuario.objects.get(username='nuevo').rol.codigo, 'TECNICO')
