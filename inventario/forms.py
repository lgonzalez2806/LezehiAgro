from decimal import Decimal

from django import forms

from comun.forms import EstiloTailwindMixin

from .models import Kardex, Repuesto


class RepuestoForm(EstiloTailwindMixin, forms.ModelForm):
    """Alta/edición de un repuesto.
    
    La existencia NO se edita aquí: se mueve con el kardex.
    """

    existencia_inicial = forms.DecimalField(
        label='Existencia inicial', min_value=0, decimal_places=2, initial=0, required=False,
        help_text='Solo al crear. Se registra como una entrada en el kardex.',
    )

    class Meta:
        model = Repuesto
        fields = ('codigo','nombre', 'descripcion', 'unidad', 'costo', 'precio_venta', 'stock_minimo',
                  'ubicacion', 'activo')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:  # al editar no se muestra la existencia inicial
            del self.fields['existencia_inicial']


class MovimientoForm(EstiloTailwindMixin, forms.Form):
    """Registro manual de un movimiento de kardex."""

    tipo = forms.ChoiceField(choices=Kardex.Tipo.choices)
    cantidad = forms.DecimalField(
        min_value=0, decimal_places=2,
        help_text='Entrada/Salida: cantidad que entra o sale. Ajuste: existencia REAL contada.',
    )
    costo_unitario = forms.DecimalField(
        label='Costo unitario (opcional)', min_value=0, decimal_places=2, required=False,
        help_text='Solo para entradas: actualiza el costo del repuesto.',
    )
    motivo = forms.CharField(max_length=200, required=False,
                             help_text='Ej.: compra a proveedor, conteo físico, daño...')

    def clean(self):
        datos = super().clean()
        if datos.get('tipo') != Kardex.Tipo.AJUSTE and datos.get('cantidad') == Decimal('0'):
            self.add_error('cantidad', 'La cantidad debe ser mayor que cero.')
        return datos
