"""Pruebas de login, logout y control de acceso por rol."""
from django.test import TestCase
from django.urls import reverse

from .models import Rol, Usuario
from .permisos import ADMIN, SUPERVISOR, TECNICO

CLAVE = 'Clave-Segura-123'


def crear_usuario(username, codigo_rol):
    rol, _ = Rol.objects.get_or_create(codigo=codigo_rol, defaults={'nombre': codigo_rol.title()})
    return Usuario.objects.create_user(username, f'{username}@x.com', CLAVE, rol=rol)


class LoginTests(TestCase):
    def setUp(self):
        crear_usuario('ana', ADMIN)

    def test_panel_requiere_login(self):
        r = self.client.get(reverse('panel:inicio'))
        self.assertRedirects(r, f"{reverse('cuentas:login')}?next=/")

    def test_login_correcto(self):
        r = self.client.post(reverse('cuentas:login'), {'username': 'ana', 'password': CLAVE})
        self.assertRedirects(r, reverse('panel:inicio'))

    def test_login_incorrecto(self):
        r = self.client.post(reverse('cuentas:login'), {'username': 'ana', 'password': 'mala'})
        self.assertEqual(r.status_code, 200)

    def test_logout(self):
        self.client.login(username='ana', password=CLAVE)
        r = self.client.post(reverse('cuentas:logout'))
        self.assertRedirects(r, reverse('cuentas:login'))

    def test_superusuario_recibe_rol_admin(self):
        su = Usuario.objects.create_superuser('root', 'root@x.com', CLAVE)
        self.assertEqual(su.rol.codigo, ADMIN)


class PermisosPorRolTests(TestCase):
    """Matriz de acceso definida en cuentas/permisos.py."""

    def acceso(self, username, nombre_url):
        self.client.login(username=username, password=CLAVE)
        return self.client.get(reverse(nombre_url)).status_code

    def test_admin_ve_todo(self):
        crear_usuario('admin1', ADMIN)
        for url in ('clientes:lista', 'equipos:lista', 'inventario:lista', 'cuentas:usuario_lista'):
            self.assertEqual(self.acceso('admin1', url), 200, url)

    def test_solo_admin_gestiona_usuarios(self):
        crear_usuario('tec', TECNICO)
        crear_usuario('sup', SUPERVISOR)
        self.assertEqual(self.acceso('tec', 'cuentas:usuario_lista'), 403)
        self.assertEqual(self.acceso('sup', 'cuentas:usuario_lista'), 403)

    def test_supervisor_crea_clientes_pero_no_movimientos_de_inventario(self):
        crear_usuario('sup', SUPERVISOR)
        self.assertEqual(self.acceso('sup', 'clientes:crear'), 200)
        self.assertEqual(self.acceso('sup', 'inventario:crear'), 403)

    def test_tecnico_no_crea_clientes_pero_si_planes(self):
        crear_usuario('tec', TECNICO)
        self.assertEqual(self.acceso('tec', 'clientes:crear'), 403)
        self.assertEqual(self.acceso('tec', 'mantenimiento:plan_crear'), 200)

    def test_menu_oculta_lo_no_permitido(self):
        crear_usuario('sup', SUPERVISOR)
        self.client.login(username='sup', password=CLAVE)
        html = self.client.get(reverse('panel:inicio')).content.decode()
        self.assertNotIn(reverse('cuentas:usuario_lista'), html)
        self.assertIn(reverse('clientes:lista'), html)
