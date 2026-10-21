"""Carga datos de ejemplo para probar el sistema: python manage.py seed_demo

- Es idempotente: se puede ejecutar varias veces sin duplicar datos.
- Crea los 3 roles, 3 usuarios de ejemplo, clientes, equipos, repuestos y planes de mantenimiento.
- Contraseña de los usuarios de ejemplo: la que pases con --password; si no, se genera una
  aleatoria que se muestra UNA sola vez al terminar. Solo para desarrollo local.
"""
import secrets
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from clientes.models import Cliente
from cuentas import permisos
from cuentas.models import Rol, Usuario
from equipos.models import Equipo
from inventario.models import Kardex, Repuesto
from inventario.services import registrar_movimiento
from mantenimiento.models import PlanMantenimiento

ROLES = {
    permisos.ADMIN: ('Administrador', 'Acceso total, incluida la gestión de usuarios.'),
    permisos.TECNICO: ('Técnico', 'Registra planes de mantenimiento y movimientos de inventario; consulta clientes y equipos.'),
    permisos.SUPERVISOR: ('Supervisor', 'Registra clientes y equipos; consulta el resto.'),
}


class Command(BaseCommand):
    help = 'Crea roles y datos de ejemplo (idempotente).'

    def add_arguments(self, parser):
        parser.add_argument('--password', help='Contraseña para los usuarios de ejemplo.')

    @transaction.atomic
    def handle(self, *args, **opciones):
        for codigo, (nombre, descripcion) in ROLES.items():
            Rol.objects.update_or_create(codigo=codigo, defaults={'nombre': nombre, 'descripcion': descripcion})
        clave = opciones['password'] or secrets.token_urlsafe(9)
        usuarios = self._usuarios(clave)
        clientes = self._clientes()
        equipos = self._equipos(clientes)
        self._repuestos(usuarios['tecnico_demo'])
        self._planes(equipos)

        self.stdout.write(self.style.SUCCESS('Datos de ejemplo listos.'))
        self.stdout.write('Usuarios: admin_demo, tecnico_demo, supervisor_demo')
        if not opciones['password']:
            self.stdout.write(f'Contraseña generada (solo se muestra ahora): {clave}')

    def _usuarios(self, clave):
        definicion = [
            ('admin_demo', 'Ana', 'Administradora', permisos.ADMIN),
            ('tecnico_demo', 'Tomás', 'Técnico', permisos.TECNICO),
            ('supervisor_demo', 'Samuel', 'Supervisor', permisos.SUPERVISOR),
        ]
        resultado = {}
        for username, nombre, apellido, codigo in definicion:
            usuario, creado = Usuario.objects.get_or_create(
                username=username,
                defaults={'first_name': nombre, 'last_name': apellido,
                          'email': f'{username}@ejemplo.local', 'rol': Rol.objects.get(codigo=codigo)},
            )
            if creado:  # no se pisa la contraseña de usuarios que ya existían
                usuario.set_password(clave)
                usuario.save()
            resultado[username] = usuario
        return resultado

    def _clientes(self):
        datos = [
            ('Finca El Roble S.A.', Cliente.Tipo.JURIDICA, '155-1234-5678', '6000-1111', 'Carlos Mendoza'),
            ('Agropecuaria Los Llanos', Cliente.Tipo.JURIDICA, '155-8765-4321', '6000-2222', 'Marta Quintero'),
            ('José Ramírez', Cliente.Tipo.NATURAL, '8-123-456', '6000-3333', ''),
        ]
        return [
            Cliente.objects.get_or_create(
                documento=doc, defaults={'nombre': nombre, 'tipo': tipo, 'telefono': tel,
                                         'contacto': contacto, 'correo': ''})[0]
            for nombre, tipo, doc, tel, contacto in datos
        ]

    def _equipos(self, clientes):
        datos = [
            # clave interna, serie, tipo, marca, modelo, año, índice del cliente
            ('TR-001', 'SN-JD-5075E-001', Equipo.Tipo.TRACTOR, 'John Deere', '5075E', 2019, 0),
            ('TR-002', 'SN-NH-T6-002', Equipo.Tipo.TRACTOR, 'New Holland', 'T6.145', 2021, 0),
            ('CO-001', 'SN-HU-CESPED-003', Equipo.Tipo.CORTACESPED, 'Honda', 'HRX217', 2018, 1),
            ('PU-001', 'SN-JA-UNI-004', Equipo.Tipo.PULVERIZADOR, 'Jacto', 'Uniport 3030', 2020, 1),
            ('SE-001', 'SN-ST-MS250-005', Equipo.Tipo.MOTOSIERRA, 'Stihl', 'MS 250', 2017, 2),
        ]
        # El código interno (EQ-0001...) lo genera el modelo; se identifica cada equipo por su serie.
        return {
            clave: Equipo.objects.get_or_create(
                numero_serie=serie,
                defaults={'tipo': tipo, 'marca': marca, 'modelo': modelo,
                          'anio': anio, 'cliente': clientes[idx]})[0]
            for clave, serie, tipo, marca, modelo, anio, idx in datos
        }

    def _repuestos(self, tecnico):
        datos = [
            # clave interna, nombre, unidad (PIE u OZ), costo, stock mínimo, existencia inicial
            ('FIL-ACE-01', 'Filtro de aceite motor', 'PIE', '18.50', '5', '12'),
            ('FIL-AIR-01', 'Filtro de aire primario', 'PIE', '32.00', '4', '8'),
            ('FIL-COM-01', 'Filtro de combustible', 'PIE', '14.75', '5', '3'),
            ('ACE-15W40', 'Aceite de motor 15W-40', 'OZ', '6.80', '40', '120'),
            ('GRA-LIT-01', 'Grasa de litio multiuso', 'OZ', '5.20', '10', '25'),
            ('COR-HIL-01', 'Correa del alternador', 'PIE', '27.30', '2', '6'),
            ('BUJ-DIE-01', 'Inyector diésel reconstruido', 'PIE', '145.00', '2', '2'),
        ]
        # El código interno (REP-0001...) lo genera el modelo; se identifica cada repuesto por su nombre.
        resultado = {}
        for clave, nombre, unidad, costo, minimo, inicial in datos:
            repuesto, creado = Repuesto.objects.get_or_create(
                nombre=nombre,
                defaults={'unidad': unidad, 'costo': Decimal(costo),
                          'stock_minimo': Decimal(minimo)})
            if creado:
                registrar_movimiento(repuesto, Kardex.Tipo.ENTRADA, Decimal(inicial),
                                     usuario=tecnico, motivo='Existencia inicial')
            resultado[clave] = repuesto
        return resultado

    def _planes(self, equipos):
        hoy = date.today()
        planes = [
            # equipo, nombre, se repite cada (días), hace cuántos días fue el último
            ('TR-001', 'Cambio de aceite y filtros', 180, 200),   # vencido
            ('TR-002', 'Servicio general', 120, 30),              # al día
            ('CO-001', 'Revisión pre-cosecha', 120, 110),         # próximo
            ('PU-001', 'Engrase y revisión de boquillas', 90, 80),  # próximo
        ]
        for codigo, nombre, dias, hace in planes:
            PlanMantenimiento.objects.get_or_create(
                equipo=equipos[codigo], nombre=nombre,
                defaults={'intervalo_dias': dias, 'ultima_fecha': hoy - timedelta(days=hace)})
