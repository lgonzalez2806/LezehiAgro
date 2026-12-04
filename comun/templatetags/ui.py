"""Etiquetas de plantilla para la interfaz (Tailwind).

Los modelos devuelven un nombre de color semántico (`estado_clase`: success, warning,
danger, secondary, info) y este filtro lo traduce a clases de Tailwind:

    <span class="badge {{ objeto.estado_clase|badge }}">...</span>

Para cambiar los colores de los estados en todo el sistema, edita COLORES.
"""
from django import template

register = template.Library()

COLORES = {
    'success': 'bg-green-100 text-green-800',
    'warning': 'bg-amber-100 text-amber-800',
    'danger': 'bg-red-100 text-red-800',
    'info': 'bg-sky-100 text-sky-800',
    'secondary': 'bg-slate-200 text-slate-700',
}


@register.filter
def badge(nombre):
    return COLORES.get(nombre, COLORES['secondary'])
