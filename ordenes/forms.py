"""Formularios del módulo Órdenes de trabajo."""
from django import forms
from django.utils import timezone

from comun.forms import EstiloTailwindMixin, widget_fecha_hora
from cuentas.models import Usuario
from cuentas.permisos import TECNICO
from equipos.models import Equipo
from garantias.models import Garantia
from garantias.services import verificar_garantia
from inventario.models import Repuesto

from .models import CierreTecnico, Cotizacion, Entrega, Evidencia, OrdenTrabajo, OtroCargo, Tarifa
from .services import ordenes_en_conflicto

Estado = OrdenTrabajo.Estado


def tecnicos_activos():
    return Usuario.objects.filter(is_active=True, rol__codigo=TECNICO).order_by('first_name', 'last_name')


class OrdenForm(EstiloTailwindMixin, forms.ModelForm):
    """Alta y edición de la orden: equipo, horario, falla reportada y cobertura (garantía o cliente)."""

    class Meta:
        model = OrdenTrabajo
        fields = ('equipo', 'fecha_ingreso', 'inicio_programado', 'fin_programado',
                  'falla_reportada', 'prioridad', 'tipo_cobertura', 'garantia',
                  'garantia_condiciones_ok', 'observaciones')
        widgets = {
            'fecha_ingreso': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'inicio_programado': widget_fecha_hora(),
            'fin_programado': widget_fecha_hora(),
            'falla_reportada': forms.Textarea(attrs={'rows': 3}),
            'observaciones': forms.Textarea(attrs={'rows': 2}),
        }
        help_texts = {
            'garantia': 'Solo si la cobertura es «Garantía». Se comprueba equipo, vigencia y condiciones.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['equipo'].queryset = Equipo.objects.exclude(estado=Equipo.Estado.BAJA)
        self.fields['garantia'].queryset = Garantia.objects.select_related('equipo').filter(activa=True)
        self.fields['inicio_programado'].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M']
        self.fields['fin_programado'].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M']
        self.cobertura_bloqueada = False
        if self.instance.pk:
            # El equipo no cambia nunca; la cobertura se bloquea cuando ya se está reparando.
            self.fields['equipo'].disabled = True
            self.cobertura_bloqueada = self.instance.estado in (
                Estado.EN_REPARACION, Estado.EN_PRUEBA)
            if self.cobertura_bloqueada:
                for nombre in ('tipo_cobertura', 'garantia', 'garantia_condiciones_ok'):
                    self.fields[nombre].disabled = True
            # La garantía ya elegida se sigue mostrando aunque luego se haya anulado.
            if self.instance.garantia_id:
                self.fields['garantia'].queryset = Garantia.objects.select_related('equipo').filter(
                    activa=True) | Garantia.objects.filter(pk=self.instance.garantia_id)

    def clean(self):
        datos = super().clean()
        inicio, fin = datos.get('inicio_programado'), datos.get('fin_programado')
        if inicio and fin:
            if fin <= inicio:
                self.add_error('fin_programado', 'El fin debe ser posterior al inicio.')
            elif self.instance.pk:
                self._revisar_tecnicos_asignados(inicio, fin)
        if not self.cobertura_bloqueada:
            self._revisar_cobertura(datos)
        return datos

    def _revisar_tecnicos_asignados(self, inicio, fin):
        """Si cambia el horario, los técnicos ya asignados no deben chocar con otra orden."""
        for asignacion in self.instance.asignaciones.select_related('tecnico'):
            if ordenes_en_conflicto(asignacion.tecnico, inicio, fin, excluir=self.instance):
                self.add_error(None, f'El nuevo horario choca con otra orden de '
                                     f'{asignacion.tecnico.nombre_completo}.')

    def _revisar_cobertura(self, datos):
        """Antes de marcar garantía se comprueba equipo, vigencia, fechas y condiciones."""
        if datos.get('tipo_cobertura') != OrdenTrabajo.Cobertura.GARANTIA:
            datos['garantia'] = None
            datos['garantia_condiciones_ok'] = False
            return
        garantia, equipo, fecha = datos.get('garantia'), datos.get('equipo'), datos.get('fecha_ingreso')
        if garantia is None:
            self.add_error('garantia', 'Selecciona la garantía que cubre esta reparación.')
            return
        if equipo and fecha:
            for problema in verificar_garantia(garantia, equipo, fecha):
                self.add_error('garantia', problema)
        if not datos.get('garantia_condiciones_ok'):
            self.add_error('garantia_condiciones_ok',
                           'Confirma que la falla cumple las condiciones de la garantía.')

    def save(self, commit=True):
        orden = super().save(commit=False)
        if orden.garantia_id and orden.es_garantia and not self.cobertura_bloqueada:
            orden.garantia_validada_en = timezone.now()
        elif not orden.es_garantia:
            orden.garantia_validada_en = None
        if commit:
            orden.save()
        return orden


class DiagnosticoForm(EstiloTailwindMixin, forms.ModelForm):
    """Diagnóstico técnico, causa probable, prioridad, severidad y condición del equipo."""

    class Meta:
        model = OrdenTrabajo
        fields = ('diagnostico', 'causa_probable', 'prioridad', 'severidad', 'condicion_equipo')
        widgets = {
            'diagnostico': forms.Textarea(attrs={'rows': 3}),
            'causa_probable': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre in ('diagnostico', 'causa_probable', 'severidad', 'condicion_equipo'):
            self.fields[nombre].required = True


class AsignacionForm(EstiloTailwindMixin, forms.Form):
    tecnico = forms.ModelChoiceField(queryset=Usuario.objects.none(), label='Técnico')

    def __init__(self, *args, orden, **kwargs):
        super().__init__(*args, **kwargs)
        asignados = orden.asignaciones.values_list('tecnico_id', flat=True)
        self.fields['tecnico'].queryset = tecnicos_activos().exclude(pk__in=asignados)
        self.fields['tecnico'].label_from_instance = lambda u: u.nombre_completo


class CotizacionForm(EstiloTailwindMixin, forms.ModelForm):
    class Meta:
        model = Cotizacion
        fields = ('detalle', 'mano_obra', 'repuestos', 'otros_cargos', 'vigencia_dias')
        widgets = {'detalle': forms.Textarea(attrs={'rows': 3})}

    def clean(self):
        datos = super().clean()
        total = sum((datos.get(c) or 0) for c in ('mano_obra', 'repuestos', 'otros_cargos'))
        if not self.errors and total <= 0:
            raise forms.ValidationError('El total de la cotización debe ser mayor que cero.')
        return datos


class RespuestaCotizacionForm(EstiloTailwindMixin, forms.Form):
    decision = forms.ChoiceField(label='Respuesta del cliente',
                                 choices=[('APROBAR', 'Aprobó la cotización'),
                                          ('RECHAZAR', 'Rechazó la cotización')])
    respondida_por = forms.CharField(label='Nombre del cliente que responde', max_length=120)
    nota = forms.CharField(label='Observación', max_length=250, required=False,
                           help_text='Ej.: aprobó por llamada, por correo, firmó la orden...')


class ConsumoForm(EstiloTailwindMixin, forms.Form):
    repuesto = forms.ModelChoiceField(queryset=Repuesto.objects.none(), label='Repuesto')
    cantidad = forms.DecimalField(label='Cantidad', min_value=0.01, decimal_places=2)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['repuesto'].queryset = Repuesto.objects.filter(activo=True).order_by('nombre')
        self.fields['repuesto'].label_from_instance = (
            lambda r: f'{r.codigo} · {r.nombre} (existencia {r.existencia})')


class ManoObraForm(EstiloTailwindMixin, forms.Form):
    tecnico = forms.ModelChoiceField(queryset=Usuario.objects.none(), label='Técnico')
    descripcion = forms.CharField(label='Trabajo realizado', max_length=200)
    horas = forms.DecimalField(label='Horas', min_value=0.01, max_digits=6, decimal_places=2)
    tarifa = forms.ModelChoiceField(queryset=Tarifa.objects.none(), label='Tarifa')

    def __init__(self, *args, orden, **kwargs):
        super().__init__(*args, **kwargs)
        ids = orden.asignaciones.values_list('tecnico_id', flat=True)
        self.fields['tecnico'].queryset = Usuario.objects.filter(pk__in=ids)
        self.fields['tecnico'].label_from_instance = lambda u: u.nombre_completo
        self.fields['tarifa'].queryset = Tarifa.objects.filter(activa=True)


class CargoForm(EstiloTailwindMixin, forms.ModelForm):
    class Meta:
        model = OtroCargo
        fields = ('descripcion', 'monto')


class TarifaForm(EstiloTailwindMixin, forms.ModelForm):
    class Meta:
        model = Tarifa
        fields = ('nombre', 'valor_hora', 'activa')


class EvidenciaForm(EstiloTailwindMixin, forms.ModelForm):
    class Meta:
        model = Evidencia
        fields = ('tipo', 'descripcion', 'archivo')


class CierreTecnicoForm(EstiloTailwindMixin, forms.ModelForm):
    class Meta:
        model = CierreTecnico
        fields = ('trabajo_realizado', 'resultado_pruebas', 'pruebas_ok', 'recomendaciones')
        widgets = {
            'trabajo_realizado': forms.Textarea(attrs={'rows': 4}),
            'resultado_pruebas': forms.Textarea(attrs={'rows': 3}),
            'recomendaciones': forms.Textarea(attrs={'rows': 2}),
        }
        help_texts = {
            'pruebas_ok': 'Sin esta confirmación no se puede finalizar la orden.',
        }


class EntregaForm(EstiloTailwindMixin, forms.ModelForm):
    class Meta:
        model = Entrega
        fields = ('recibido_por', 'documento_recibe', 'conforme', 'observaciones')
        widgets = {'observaciones': forms.Textarea(attrs={'rows': 3})}
        help_texts = {'observaciones': 'Obligatoria si el cliente no está conforme.'}
