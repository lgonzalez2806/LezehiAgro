"""Pruebas de equipos: código manual, serie en mayúsculas y lista de tipos."""
from django.test import TestCase

from clientes.models import Cliente

from .forms import EquipoForm
from .models import Equipo


class EquipoTests(TestCase):
    def setUp(self):
        self.cliente = Cliente.objects.create(nombre='Finca A', documento='1-1', telefono='6000')

    def crear(self, serie, codigo=None, **extra):
        return Equipo.objects.create(cliente=self.cliente, codigo_interno=codigo or f'C-{serie}',
                                     numero_serie=serie, marca='M', modelo='X', anio=2020, **extra)

    def datos_form(self, **extra):
        datos = {'codigo_interno': 'tr-001', 'cliente': self.cliente.pk, 'numero_serie': 'abc-123', 'tipo': 'TRACTOR',
                 'marca': 'JD', 'modelo': 'X', 'anio': 2021, 'estado': 'OPERATIVO'}
        datos.update(extra)
        return datos

    def test_marca_y_modelo_se_guardan_en_mayusculas_al_crear(self):
        form = EquipoForm(self.datos_form(marca=' john deere ', modelo='5075e Pro'))
        self.assertTrue(form.is_valid(), form.errors)
        equipo = form.save()
        equipo.refresh_from_db()
        self.assertEqual((equipo.marca, equipo.modelo), ('JOHN DEERE', '5075E PRO'))

    def test_marca_y_modelo_se_guardan_en_mayusculas_al_editar(self):
        equipo = self.crear('S1')
        form = EquipoForm(self.datos_form(codigo_interno='C-S1', numero_serie='S1', marca='stihl',
                                          modelo='ms 250'),
                          instance=equipo)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        equipo.refresh_from_db()
        self.assertEqual((equipo.marca, equipo.modelo), ('STIHL', 'MS 250'))

    def test_marca_y_modelo_en_mayusculas_tambien_al_guardar_por_codigo(self):
        equipo = Equipo.objects.create(cliente=self.cliente, codigo_interno='C-9', numero_serie='S9', marca='honda',
                                       modelo='hrx217', anio=2020)
        self.assertEqual((equipo.marca, equipo.modelo), ('HONDA', 'HRX217'))

    def test_codigo_interno_se_escribe_a_mano_y_se_respeta(self):
        self.assertEqual(self.crear('S1', codigo='TR-001').codigo_interno, 'TR-001')

    def test_el_formulario_pide_el_codigo_y_es_obligatorio(self):
        self.assertIn('codigo_interno', EquipoForm().fields)
        form = EquipoForm(self.datos_form(codigo_interno=''))
        self.assertFalse(form.is_valid())
        self.assertIn('codigo_interno', form.errors)

    def test_codigo_repetido_se_rechaza(self):
        self.crear('S1', codigo='TR-001')
        form = EquipoForm(self.datos_form(codigo_interno='TR-001', numero_serie='OTRA'))
        self.assertFalse(form.is_valid())
        self.assertIn('codigo_interno', form.errors)

    def test_serie_se_guarda_en_mayusculas_y_admite_cualquier_caracter(self):
        equipo = self.crear('  ab-12/x_9 #é ')
        equipo.refresh_from_db()
        self.assertEqual(equipo.numero_serie, 'AB-12/X_9 #É')

    def test_formulario_pasa_la_serie_a_mayusculas(self):
        form = EquipoForm(self.datos_form())
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['numero_serie'], 'ABC-123')

    def test_serie_repetida_se_detecta_sin_importar_mayusculas(self):
        self.crear('ABC-123')
        form = EquipoForm(self.datos_form(numero_serie='abc-123'))
        self.assertFalse(form.is_valid())
        self.assertIn('numero_serie', form.errors)

    def test_lista_de_tipos_es_la_solicitada(self):
        etiquetas = [etiqueta for _, etiqueta in Equipo.Tipo.choices]
        self.assertEqual(etiquetas, [
            'CORTACESPED', 'DESMALEZADORA', 'MOTOSIERRA', 'FUMIGADORA', 'PULVERIZADOR',
            'AHOYADORA', 'TRACTOR', 'GENERADOR', 'MOTOBOMBA', 'BOMBA (MOCHILA)', 'CORTASETOS',
            'HIDROLAVADORA', 'MONOCULTOR', 'PODADORA DE ALTURA', 'MOTOR ESTACIONARIO',
            'TAMPER', 'TRONZADORA'])

    def test_tipo_invalido_se_rechaza(self):
        form = EquipoForm(self.datos_form(tipo='COSECHADORA'))
        self.assertFalse(form.is_valid())
        self.assertIn('tipo', form.errors)
