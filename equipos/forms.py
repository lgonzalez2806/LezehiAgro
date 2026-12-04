from django import forms

from clientes.models import Cliente
from comun.forms import EstiloTailwindMixin

from .models import Equipo


class EquipoForm(EstiloTailwindMixin, forms.ModelForm):
    """Codigo Interno, Serie, marca y modelo se escriben y guardan en MAYÚSCULAS."""

    class Meta:
        model = Equipo
        fields = ('codigo_interno','cliente', 'numero_serie', 'tipo', 'marca', 'modelo',
                  'anio', 'estado', 'observaciones')
        widgets = {
            'numero_serie': forms.TextInput(attrs={'class': 'uppercase'}),
            'marca': forms.TextInput(attrs={'class': 'uppercase'}),
            'modelo': forms.TextInput(attrs={'class': 'uppercase'}),
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo clientes activos (más el actual del equipo si se está editando).
        clientes = Cliente.objects.filter(activo=True)
        if self.instance.pk:
            clientes = Cliente.objects.filter(activo=True) | Cliente.objects.filter(pk=self.instance.cliente_id)
        self.fields['cliente'].queryset = clientes.distinct()

    def clean_numero_serie(self):
        # Se pasa a mayúsculas ANTES de validar que no esté repetido.
        return self.cleaned_data['numero_serie'].strip().upper()

    def clean_marca(self):
        return self.cleaned_data['marca'].strip().upper()

    def clean_modelo(self):
        return self.cleaned_data['modelo'].strip().upper()

    def clean_codigo_interno(self):
            return self.cleaned_data['codigo_interno'].strip().upper()
