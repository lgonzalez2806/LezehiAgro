from django import forms

from comun.forms import EstiloTailwindMixin, widget_fecha
from equipos.models import Equipo

from .models import Garantia


class GarantiaForm(EstiloTailwindMixin, forms.ModelForm):
    class Meta:
        model = Garantia
        fields = ('equipo', 'referencia', 'fecha_inicio', 'fecha_fin', 'condiciones', 'activa')
        widgets = {
            'fecha_inicio': widget_fecha(),
            'fecha_fin': widget_fecha(),
            'condiciones': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['equipo'].queryset = Equipo.objects.exclude(estado=Equipo.Estado.BAJA)
        self.fields['equipo'].required = True

    def clean_condiciones(self):
        condiciones = self.cleaned_data['condiciones'].strip()
        if not condiciones:
            raise forms.ValidationError('Escribe las condiciones de la garantía.')
        return condiciones
