"""Ayudas para formularios: aplica el estilo Tailwind CSS a todos los campos."""
from django import forms

CLASE_CAMPO = (
    'mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm '
    'shadow-sm focus:border-green-600 focus:outline-none focus:ring-2 focus:ring-green-200'
)
CLASE_CHECK = 'h-4 w-4 rounded border-slate-300 text-green-700 focus:ring-green-500'


class EstiloTailwindMixin:
    """Añade las clases de Tailwind a cada widget sin repetirlas campo por campo.

    Uso: `class MiForm(EstiloTailwindMixin, forms.ModelForm): ...`
    Para cambiar el aspecto de TODOS los formularios basta editar CLASE_CAMPO / CLASE_CHECK.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            widget = campo.widget
            clase = CLASE_CHECK if isinstance(widget, forms.CheckboxInput) else CLASE_CAMPO
            widget.attrs['class'] = f"{widget.attrs.get('class', '')} {clase}".strip()


def widget_fecha():
    """Selector de fecha del navegador (<input type="date">)."""
    return forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')


def widget_fecha_hora():
    """Selector de fecha y hora del navegador (<input type="datetime-local">)."""
    return forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M')
