"""Pruebas del kardex: toda variación de existencia pasa por registrar_movimiento."""
import csv
import os
import tempfile
from decimal import Decimal
from io import StringIO

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase

from .forms import RepuestoForm
from .models import Kardex, Repuesto
from .services import StockInsuficiente, registrar_movimiento


class RepuestoTests(TestCase):
    def test_codigo_se_escribe_a_mano_y_se_respeta(self):
        self.assertEqual(Repuesto.objects.create(codigo='X-9', nombre='C').codigo, 'X-9')

    def test_el_formulario_pide_el_codigo_y_es_obligatorio(self):
        self.assertIn('codigo', RepuestoForm().fields)
        form = RepuestoForm({'codigo': '', 'nombre': 'A', 'unidad': 'UND', 'costo': 1,
                             'precio_venta': 2, 'stock_minimo': 0})
        self.assertFalse(form.is_valid())
        self.assertIn('codigo', form.errors)

    def test_codigo_repetido_se_rechaza(self):
        Repuesto.objects.create(codigo='X-9', nombre='C')
        form = RepuestoForm({'codigo': 'X-9', 'nombre': 'D', 'unidad': 'UND', 'costo': 1,
                             'precio_venta': 2, 'stock_minimo': 0})
        self.assertFalse(form.is_valid())
        self.assertIn('codigo', form.errors)

    def test_unidades_disponibles(self):
        self.assertEqual(list(Repuesto.Unidad.choices),
                         [('UND', 'Unidad'), ('PIE', 'Pies'), ('OZ', 'Onzas')])
        self.assertEqual(Repuesto.objects.create(codigo='D', nombre='D').unidad, 'PIE')  # valor por defecto

    def test_precio_de_venta_y_margen(self):
        r = Repuesto.objects.create(codigo='E', nombre='E', costo=Decimal('10'), precio_venta=Decimal('12.5'))
        self.assertEqual(r.margen, Decimal('2.5'))
        self.assertIn('precio_venta', RepuestoForm().fields)


class ImportarRepuestosTests(TestCase):
    """Comando importar_repuestos: existencia inicial, regla de precio y repetibilidad."""

    def csv(self, filas):
        archivo = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False, encoding='utf-8', newline='')
        escritor = csv.writer(archivo)
        escritor.writerow(['descripcion', 'precioventa', 'costo'])
        escritor.writerows(filas)
        archivo.close()
        self.addCleanup(os.remove, archivo.name)
        return archivo.name

    def importar(self, ruta, *extra):
        salida = StringIO()
        call_command('importar_repuestos', ruta, *extra, stdout=salida)
        return salida.getvalue()

    def test_crea_con_existencia_10_codigo_automatico_y_kardex(self):
        self.importar(self.csv([['FILTRO A', '10', '5'], ['ACEITE, 1/4 GL', '8', '4']]))
        a = Repuesto.objects.get(nombre='FILTRO A')
        self.assertEqual(a.existencia, 10)
        self.assertEqual(a.unidad, 'UND')
        self.assertTrue(a.codigo.startswith('REP-'))
        self.assertEqual(a.movimientos.get().tipo, Kardex.Tipo.ENTRADA)
        self.assertTrue(Repuesto.objects.filter(nombre='ACEITE, 1/4 GL').exists())  # coma dentro del nombre

    def test_precio_es_el_mayor_entre_la_lista_y_costo_mas_10_por_ciento(self):
        self.importar(self.csv([
            ['NORMAL', '20', '10'],         # lista 20 > 11.00 -> se respeta
            ['BAJO COSTO', '10.5', '10'],   # lista 10.5 < 11.00 -> 11.00
            ['PERDIDA', '5', '10'],         # lista < costo -> 11.00
            ['SIN PRECIO', '0.01', '2.25']  # lista 0.01 -> 2.48
        ]))
        precio = lambda n: Repuesto.objects.get(nombre=n).precio_venta
        self.assertEqual(precio('NORMAL'), Decimal('20.00'))
        self.assertEqual(precio('BAJO COSTO'), Decimal('11.00'))
        self.assertEqual(precio('PERDIDA'), Decimal('11.00'))
        self.assertEqual(precio('SIN PRECIO'), Decimal('2.48'))

    def test_redondea_a_centavos(self):
        self.importar(self.csv([['REDONDEO', '4.2056', '1.176']]))
        r = Repuesto.objects.get(nombre='REDONDEO')
        self.assertEqual((r.costo, r.precio_venta), (Decimal('1.18'), Decimal('4.21')))

    def test_es_repetible_no_duplica_ni_cambia_existencia(self):
        ruta = self.csv([['FILTRO A', '10', '5']])
        self.importar(ruta)
        Repuesto.objects.get(nombre='FILTRO A')
        self.importar(ruta)
        self.assertEqual(Repuesto.objects.filter(nombre='FILTRO A').count(), 1)
        self.assertEqual(Kardex.objects.count(), 1)

    def test_simular_no_guarda_nada(self):
        self.importar(self.csv([['FILTRO A', '10', '5']]), '--simular')
        self.assertEqual(Repuesto.objects.count(), 0)
        self.assertEqual(Kardex.objects.count(), 0)

    def test_opciones_existencia_y_margen(self):
        self.importar(self.csv([['FILTRO A', '1', '10']]), '--existencia', '3', '--margen', '50')
        r = Repuesto.objects.get(nombre='FILTRO A')
        self.assertEqual((r.existencia, r.precio_venta), (3, Decimal('15.00')))

    def test_el_csv_incluido_se_puede_cargar(self):
        salida = self.importar(str(settings.BASE_DIR / 'datos' / 'repuestos_iniciales.csv'))
        self.assertIn('Creados: 94', salida)
        self.assertFalse([r for r in Repuesto.objects.all() if r.precio_venta < r.costo])


class KardexTests(TestCase):
    def setUp(self):
        self.repuesto = Repuesto.objects.create(codigo='R1', nombre='Filtro', costo=Decimal('10'))

    def test_entrada_suma_y_registra_kardex(self):
        registrar_movimiento(self.repuesto, Kardex.Tipo.ENTRADA, 10, costo_unitario=Decimal('12'))
        self.repuesto.refresh_from_db()
        self.assertEqual(self.repuesto.existencia, 10)
        self.assertEqual(self.repuesto.costo, 12)
        self.assertEqual(self.repuesto.movimientos.count(), 1)

    def test_salida_resta(self):
        registrar_movimiento(self.repuesto, Kardex.Tipo.ENTRADA, 10)
        registrar_movimiento(self.repuesto, Kardex.Tipo.SALIDA, 4)
        self.repuesto.refresh_from_db()
        self.assertEqual(self.repuesto.existencia, 6)

    def test_salida_sin_stock_falla_y_no_cambia_nada(self):
        registrar_movimiento(self.repuesto, Kardex.Tipo.ENTRADA, 2)
        with self.assertRaises(StockInsuficiente):
            registrar_movimiento(self.repuesto, Kardex.Tipo.SALIDA, 5)
        self.repuesto.refresh_from_db()
        self.assertEqual(self.repuesto.existencia, 2)
        self.assertEqual(self.repuesto.movimientos.count(), 1)

    def test_ajuste_fija_la_existencia_real(self):
        registrar_movimiento(self.repuesto, Kardex.Tipo.ENTRADA, 10)
        mov = registrar_movimiento(self.repuesto, Kardex.Tipo.AJUSTE, 7)
        self.repuesto.refresh_from_db()
        self.assertEqual(self.repuesto.existencia, 7)
        self.assertEqual(mov.cantidad, -3)

    def test_bajo_stock(self):
        self.repuesto.stock_minimo = Decimal('5')
        self.repuesto.save()
        self.assertTrue(self.repuesto.bajo_stock)
        registrar_movimiento(self.repuesto, Kardex.Tipo.ENTRADA, 6)
        self.repuesto.refresh_from_db()
        self.assertFalse(self.repuesto.bajo_stock)
