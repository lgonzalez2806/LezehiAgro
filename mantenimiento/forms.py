from django import forms

from comun.forms import EstiloTailwindMixin, widget_fecha
from equipos.models import Equipo

from .models import PlanMantenimiento


class PlanForm(EstiloTailwindMixin, forms.ModelForm):
    class Meta:
        model = PlanMantenimiento
        fields = ('equipo', 'servicio', 'descripcion', 'intervalo_dias', 'ultima_fecha',
                  'aviso_dias', 'activo')
        widgets = {'descripcion': forms.Textarea(attrs={'rows': 2}), 'ultima_fecha': widget_fecha()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['equipo'].queryset = Equipo.objects.exclude(estado=Equipo.Estado.BAJA)
