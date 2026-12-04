"""Carga datos de ejemplo para probar el sistema: python manage.py seed_demo

- Es idempotente: se puede ejecutar varias veces sin duplicar datos.
- Crea los 3 roles, 3 usuarios de ejemplo, clientes, equipos, repuestos, planes de mantenimiento,
  tarifas, garantías y 3 órdenes de trabajo en distintos estados.
- Contraseña de los usuarios de ejemplo: la que pases con --password; si no, se genera una
  aleatoria que se muestra UNA sola vez al terminar. Solo para desarrollo local.
"""
import secrets
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from clientes.models import Cliente
from cuentas import permisos
from cuentas.models import Rol, Usuario
from equipos.models import Equipo
from garantias.models import Garantia
from inventario.models import Kardex, Repuesto
from inventario.services import registrar_movimiento
from mantenimiento.models import PlanMantenimiento
from ordenes import services as ordenes_services
from ordenes.models import OrdenTrabajo, Tarifa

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
        repuestos = self._repuestos(usuarios['tecnico_demo'])
        self._planes(equipos)
        self._ordenes(equipos, usuarios, repuestos)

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
        # El código interno es manual: aquí se usa la clave interna (TR-001...); se busca por serie.
        return {
            clave: Equipo.objects.get_or_create(
                numero_serie=serie,
                defaults={'codigo_interno': clave, 'tipo': tipo, 'marca': marca, 'modelo': modelo,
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
        # El código interno es manual: aquí se usa la clave interna (FIL-ACE-01...); se busca por nombre.
        resultado = {}
        for clave, nombre, unidad, costo, minimo, inicial in datos:
            repuesto, creado = Repuesto.objects.get_or_create(
                nombre=nombre,
                defaults={'codigo': clave, 'unidad': unidad, 'costo': Decimal(costo),
                          'precio_venta': (Decimal(costo) * Decimal('1.10')).quantize(Decimal('0.01')),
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
                equipo=equipos[codigo], servicio=nombre,
                defaults={'intervalo_dias': dias, 'ultima_fecha': hoy - timedelta(days=hace)})

    def _ordenes(self, equipos, usuarios, repuestos):
        """Tarifas, garantías y 4 órdenes: en aprobación, en reparación por garantía, borrador y entregada."""
        hoy = date.today()
        general, _ = Tarifa.objects.get_or_create(nombre='Técnico general', defaults={'valor_hora': Decimal('15.00')})
        Tarifa.objects.get_or_create(nombre='Técnico especializado', defaults={'valor_hora': Decimal('25.00')})

        vigente, _ = Garantia.objects.get_or_create(
            equipo=equipos['TR-002'], referencia='FAC-NH-2021-0458',
            defaults={'fecha_inicio': hoy - timedelta(days=200), 'fecha_fin': hoy + timedelta(days=165),
                      'condiciones': 'Cubre defectos de fábrica en motor y transmisión. No cubre '
                                     'desgaste normal, filtros ni daños por mal uso.'})
        Garantia.objects.get_or_create(
            equipo=equipos['CO-001'], referencia='FAC-HO-2018-0112',
            defaults={'fecha_inicio': hoy - timedelta(days=900), 'fecha_fin': hoy - timedelta(days=30),
                      'condiciones': 'Cubre defectos de fábrica del motor. Vencida.'})

        def horario(dias, desde=8, hasta=12):
            dia = hoy + timedelta(days=dias)
            return (timezone.make_aware(datetime.combine(dia, time(desde))),
                    timezone.make_aware(datetime.combine(dia, time(hasta))))

        tecnico, supervisor = usuarios['tecnico_demo'], usuarios['supervisor_demo']

        # 1) Cliente paga: diagnosticada y esperando que el cliente apruebe la cotización.
        falla = 'El tractor pierde potencia y sale humo negro.'
        if not OrdenTrabajo.objects.filter(falla_reportada=falla).exists():
            inicio, fin = horario(1)
            orden = OrdenTrabajo.objects.create(
                equipo=equipos['TR-001'], inicio_programado=inicio, fin_programado=fin,
                falla_reportada=falla, prioridad=OrdenTrabajo.Prioridad.ALTA, creada_por=supervisor)
            ordenes_services.asignar_tecnico(orden, tecnico, supervisor)
            for estado in ('ASIGNADA', 'EN_DIAGNOSTICO'):
                ordenes_services.cambiar_estado(orden, estado, supervisor if estado == 'ASIGNADA' else tecnico)
            orden.diagnostico = 'Inyectores obstruidos y filtro de combustible saturado.'
            orden.causa_probable = 'Combustible contaminado.'
            orden.severidad = OrdenTrabajo.Severidad.MODERADA
            orden.condicion_equipo = OrdenTrabajo.Condicion.CON_FALLAS
            orden.save()
            ordenes_services.crear_cotizacion(
                orden, usuario=supervisor, detalle='Limpieza de inyectores y cambio de filtros.',
                mano_obra=Decimal('90.00'), repuestos=Decimal('40.00'), otros_cargos=Decimal('0'))
            ordenes_services.cambiar_estado(orden, 'ESPERANDO_APROBACION', tecnico)

        # 2) Garantía vigente: en reparación, con repuesto y horas ya registrados.
        falla = 'La transmisión hace ruido al cambiar de marcha.'
        if not OrdenTrabajo.objects.filter(falla_reportada=falla).exists():
            inicio, fin = horario(2)
            orden = OrdenTrabajo.objects.create(
                equipo=equipos['TR-002'], inicio_programado=inicio, fin_programado=fin,
                falla_reportada=falla, tipo_cobertura=OrdenTrabajo.Cobertura.GARANTIA, garantia=vigente,
                garantia_condiciones_ok=True, garantia_validada_en=timezone.now(), creada_por=supervisor)
            ordenes_services.asignar_tecnico(orden, tecnico, supervisor)
            for estado in ('ASIGNADA', 'EN_DIAGNOSTICO'):
                ordenes_services.cambiar_estado(orden, estado, supervisor if estado == 'ASIGNADA' else tecnico)
            orden.diagnostico = 'Desgaste prematuro del sincronizador.'
            orden.causa_probable = 'Defecto de fábrica.'
            orden.severidad = OrdenTrabajo.Severidad.GRAVE
            orden.condicion_equipo = OrdenTrabajo.Condicion.CON_FALLAS
            orden.save()
            ordenes_services.cambiar_estado(orden, 'EN_REPARACION', tecnico)
            ordenes_services.consumir_repuesto(orden, repuestos['ACE-15W40'], Decimal('16'), tecnico)
            ordenes_services.registrar_horas(orden, tecnico, 'Desarme y cambio de sincronizador',
                                             Decimal('5.5'), general)

        # 3) Entregada: recorrido completo (sirve para ver los reportes, el cierre y el acta de entrega).
        falla = 'El motor se recalienta después de una hora de trabajo.'
        if not OrdenTrabajo.objects.filter(falla_reportada=falla).exists():
            inicio, fin = horario(-10, 8, 12)
            orden = OrdenTrabajo.objects.create(
                equipo=equipos['SE-001'], inicio_programado=inicio, fin_programado=fin,
                falla_reportada=falla, prioridad=OrdenTrabajo.Prioridad.MEDIA, creada_por=supervisor,
                fecha_ingreso=hoy - timedelta(days=10))
            ordenes_services.asignar_tecnico(orden, tecnico, supervisor)
            for estado in ('ASIGNADA', 'EN_DIAGNOSTICO'):
                ordenes_services.cambiar_estado(orden, estado, supervisor if estado == 'ASIGNADA' else tecnico)
            orden.diagnostico = 'Radiador obstruido y termostato pegado.'
            orden.causa_probable = 'Falta de limpieza.'
            orden.severidad = OrdenTrabajo.Severidad.LEVE
            orden.condicion_equipo = OrdenTrabajo.Condicion.CON_FALLAS
            orden.save()
            ordenes_services.crear_cotizacion(
                orden, usuario=supervisor, detalle='Limpieza del radiador y cambio de termostato.',
                mano_obra=Decimal('45.00'), repuestos=Decimal('15.00'), otros_cargos=Decimal('0'))
            ordenes_services.cambiar_estado(orden, 'ESPERANDO_APROBACION', tecnico)
            ordenes_services.responder_cotizacion(orden.cotizacion_pendiente, True, 'José Ramírez',
                                                  'Aprobó por teléfono.', supervisor)
            ordenes_services.cambiar_estado(orden, 'EN_REPARACION', tecnico)
            ordenes_services.consumir_repuesto(orden, repuestos['GRA-LIT-01'], Decimal('4'), tecnico)
            ordenes_services.registrar_horas(orden, tecnico, 'Limpieza y cambio de termostato',
                                             Decimal('3'), general)
            ordenes_services.cambiar_estado(orden, 'EN_PRUEBA', tecnico)
            ordenes_services.registrar_cierre(
                orden, tecnico, 'Se limpió el radiador y se cambió el termostato.',
                'Dos horas de trabajo continuo sin sobrecalentamiento.', True,
                'Limpiar el radiador cada 50 horas de uso.')
            ordenes_services.cambiar_estado(orden, 'FINALIZADA', tecnico)
            ordenes_services.registrar_entrega(orden, supervisor, 'José Ramírez', '8-123-456', True)

        # 4) Borrador: recién creada, sin técnicos.
        falla = 'La boquilla del pulverizador gotea.'
        if not OrdenTrabajo.objects.filter(falla_reportada=falla).exists():
            inicio, fin = horario(3, 9, 11)
            OrdenTrabajo.objects.create(
                equipo=equipos['PU-001'], inicio_programado=inicio, fin_programado=fin,
                falla_reportada=falla, creada_por=supervisor)
