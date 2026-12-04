"""Prueba de humo: carga los datos de ejemplo y abre todas las pantallas como Administrador."""
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from clientes.models import Cliente
from equipos.models import Equipo
from garantias.models import Garantia
from inventario.models import Repuesto
from mantenimiento.models import PlanMantenimiento
from ordenes.models import OrdenTrabajo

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
            reverse('ordenes:lista'), reverse('ordenes:crear'), reverse('ordenes:tarifa_lista'),
            reverse('ordenes:tarifa_crear'), reverse('garantias:lista'), reverse('garantias:crear'),
            reverse('panel:alertas'), reverse('reportes:resumen'), reverse('reportes:ordenes_csv'), reverse('reportes:resumen_pdf'),
            reverse('auditoria:lista'),
        ]
        for orden in OrdenTrabajo.objects.all():
            urls.append(reverse('ordenes:detalle', args=[orden.pk]))
            urls.append(reverse('ordenes:pdf', args=[orden.pk]))
            if orden.editable:  # una orden cerrada no se edita
                urls.append(reverse('ordenes:editar', args=[orden.pk]))
            if orden.admite_evidencias:
                urls.append(reverse('ordenes:evidencia_nueva', args=[orden.pk]))
            if orden.acta_entrega:
                urls.append(reverse('ordenes:acta', args=[orden.pk]))
                urls.append(reverse('ordenes:acta_pdf', args=[orden.pk]))
            if orden.estado == 'EN_PRUEBA':
                urls.append(reverse('ordenes:cierre', args=[orden.pk]))
            if orden.estado == 'FINALIZADA':
                urls.append(reverse('ordenes:entregar', args=[orden.pk]))
        for garantia in Garantia.objects.all():
            urls += [reverse('garantias:detalle', args=[garantia.pk]), reverse('garantias:editar', args=[garantia.pk])]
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
            'codigo_interno': 'kb-01', 'cliente': cliente.pk, 'numero_serie': 'sn-099x',
            'tipo': 'TRACTOR', 'marca': 'Kubota', 'modelo': 'M7', 'anio': 2022,
            'estado': 'OPERATIVO'})
        self.assertEqual(r.status_code, 302)
        equipo = Equipo.objects.get(cliente=cliente)
        self.assertEqual(equipo.codigo_interno, 'KB-01')         # escrito a mano, guardado en mayúsculas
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


class AlertasOperativasTests(TestCase):
    """Preventivos, inventario, garantías y órdenes reunidos en una sola lista de alertas."""

    @classmethod
    def setUpTestData(cls):
        from datetime import timedelta
        from decimal import Decimal

        from django.utils import timezone

        from cuentas.permisos import ADMIN
        from inventario.models import Kardex
        from inventario.services import registrar_movimiento
        from ordenes.models import Cotizacion
        from ordenes.tests import usuario

        cls.usuario = usuario('ana', ADMIN)
        hoy, ahora = timezone.localdate(), timezone.now()
        cliente = Cliente.objects.create(nombre='Finca A', documento='1-1', telefono='6000')
        cls.equipo = Equipo.objects.create(cliente=cliente, codigo_interno='TR-1', numero_serie='S1',
                                           marca='JD', modelo='X', anio=2020)
        PlanMantenimiento.objects.create(equipo=cls.equipo, servicio='Cambio de aceite', intervalo_dias=30,
                                         ultima_fecha=hoy - timedelta(days=100))
        sin_stock = Repuesto.objects.create(codigo='R-0', nombre='Agotado', costo=Decimal('5'),
                                            precio_venta=Decimal('6'), stock_minimo=Decimal('2'))
        bajo = Repuesto.objects.create(codigo='R-1', nombre='Casi agotado', costo=Decimal('5'),
                                       precio_venta=Decimal('6'), stock_minimo=Decimal('5'))
        registrar_movimiento(bajo, Kardex.Tipo.ENTRADA, 3)
        Repuesto.objects.create(codigo='R-2', nombre='Bien surtido', costo=Decimal('5'),
                                precio_venta=Decimal('6'), stock_minimo=Decimal('1'), existencia=Decimal('50'))
        Garantia.objects.create(equipo=cls.equipo, fecha_inicio=hoy - timedelta(days=300),
                                fecha_fin=hoy + timedelta(days=10), condiciones='Defectos de fábrica')
        cls.atrasada = OrdenTrabajo.objects.create(
            equipo=cls.equipo, inicio_programado=ahora - timedelta(days=3, hours=4),
            fin_programado=ahora - timedelta(days=3), falla_reportada='No arranca')
        cls.urgente = OrdenTrabajo.objects.create(
            equipo=cls.equipo, inicio_programado=ahora + timedelta(days=2),
            fin_programado=ahora + timedelta(days=2, hours=4), falla_reportada='Fuga',
            prioridad=OrdenTrabajo.Prioridad.URGENTE)
        cls.sin_entregar = OrdenTrabajo.objects.create(
            equipo=cls.equipo, inicio_programado=ahora - timedelta(days=9),
            fin_programado=ahora - timedelta(days=8), falla_reportada='Ruido')
        OrdenTrabajo.objects.filter(pk=cls.sin_entregar.pk).update(
            estado=OrdenTrabajo.Estado.FINALIZADA, fecha_finalizacion=ahora - timedelta(days=5))
        cotizacion = Cotizacion.objects.create(orden=cls.urgente, detalle='Cambio', mano_obra=Decimal('10'))
        Cotizacion.objects.filter(pk=cotizacion.pk).update(fecha_emision=ahora - timedelta(days=40))

    def textos(self):
        from . import alertas
        return [(a['categoria'], a['nivel'], a['titulo'], a['detalle']) for a in alertas.alertas_operativas()]

    def test_preventivo_vencido(self):
        self.assertTrue(any(c == 'preventivo' and n == 'danger' and 'vencido' in d for c, n, t, d in self.textos()))

    def test_stock_agotado_y_bajo_pero_no_el_surtido(self):
        inventario = [(n, t) for c, n, t, d in self.textos() if c == 'inventario']
        self.assertIn(('danger', 'R-0 · Agotado'), inventario)
        self.assertIn(('warning', 'R-1 · Casi agotado'), inventario)
        self.assertFalse(any('R-2' in t for n, t in inventario))

    def test_garantia_por_vencer(self):
        self.assertTrue(any(c == 'garantia' and 'Vence el' in d for c, n, t, d in self.textos()))

    def test_ordenes_atrasada_urgente_sin_tecnico_finalizada_sin_entregar_y_cotizacion_vencida(self):
        ordenes = [(t, d) for c, n, t, d in self.textos() if c == 'orden']
        self.assertTrue(any(self.atrasada.numero in t and 'Atrasada' in d for t, d in ordenes))
        self.assertTrue(any(self.urgente.numero in t and 'sin asignar técnico' in d for t, d in ordenes))
        self.assertTrue(any(self.sin_entregar.numero in t and 'sin entregar' in d for t, d in ordenes))
        self.assertTrue(any('COT-' in t and 'vencida' in d for t, d in ordenes))

    def test_las_urgentes_van_primero(self):
        niveles = [n for c, n, t, d in self.textos()]
        self.assertEqual(niveles, sorted(niveles, key=['danger', 'warning', 'info'].index))

    def test_sin_datos_no_hay_alertas(self):
        from . import alertas
        PlanMantenimiento.objects.all().delete()
        Repuesto.objects.update(existencia=100)
        Garantia.objects.all().delete()
        OrdenTrabajo.objects.all().delete()
        self.assertEqual(alertas.alertas_operativas(), [])

    def test_pantalla_de_alertas_y_filtro_por_categoria(self):
        self.client.login(username='ana', password='Clave-Segura-123')
        r = self.client.get(reverse('panel:alertas'))
        self.assertContains(r, 'Alertas operativas')
        self.assertContains(r, 'R-0 · Agotado')
        r = self.client.get(reverse('panel:alertas'), {'tipo': 'garantia'})
        self.assertContains(r, 'Garantía de TR-1')
        self.assertNotContains(r, 'R-0 · Agotado')

    def test_el_inicio_resume_las_alertas(self):
        self.client.login(username='ana', password='Clave-Segura-123')
        r = self.client.get(reverse('panel:inicio'))
        self.assertContains(r, 'Alertas operativas')
        self.assertGreater(r.context['total_alertas'], 0)
        self.assertGreater(r.context['alertas_urgentes'], 0)

    def test_hay_que_iniciar_sesion(self):
        self.assertEqual(self.client.get(reverse('panel:alertas')).status_code, 302)
