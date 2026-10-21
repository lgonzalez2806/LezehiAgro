from django import forms

from comun.forms import EstiloTailwindMixin

from .models import Cliente


class ClienteForm(EstiloTailwindMixin, forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ('tipo', 'nombre', 'documento', 'telefono', 'correo', 'direccion',
                  'contacto', 'notas', 'activo')
        widgets = {'notas': forms.Textarea(attrs={'rows': 3})}
