"""Formularios de cuentas: login, perfil y administración de usuarios."""
from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm, PasswordChangeForm, SetPasswordForm, UserCreationForm,
)

from comun.forms import EstiloTailwindMixin

from .models import Rol, Usuario


class LoginForm(EstiloTailwindMixin, AuthenticationForm):
    """Login con estilo Tailwind y textos en español."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Usuario'
        self.fields['username'].widget.attrs.update({'placeholder': 'Usuario', 'autofocus': True})
        self.fields['password'].label = 'Contraseña'
        self.fields['password'].widget.attrs.update({'placeholder': 'Contraseña'})


class CambiarClaveForm(EstiloTailwindMixin, PasswordChangeForm):
    """El propio usuario cambia su contraseña."""


class RestablecerClaveForm(EstiloTailwindMixin, SetPasswordForm):
    """El administrador asigna una contraseña nueva a otro usuario."""


class PerfilForm(EstiloTailwindMixin, forms.ModelForm):
    """Datos que el usuario puede editar de sí mismo (no puede cambiar su rol)."""

    class Meta:
        model = Usuario
        fields = ('first_name', 'last_name', 'email', 'telefono')
        labels = {'first_name': 'Nombre', 'last_name': 'Apellido'}


class UsuarioCrearForm(EstiloTailwindMixin, UserCreationForm):
    """Alta de usuario por el administrador (no hay registro público)."""

    rol = forms.ModelChoiceField(queryset=Rol.objects.filter(activo=True), label='Rol')

    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = ('username', 'first_name', 'last_name', 'email', 'telefono', 'rol')
        labels = {'username': 'Usuario', 'first_name': 'Nombre', 'last_name': 'Apellido'}

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if Usuario.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Ya existe un usuario con este correo.')
        return email


class UsuarioEditarForm(EstiloTailwindMixin, forms.ModelForm):
    """Edición de un usuario por el administrador: datos, rol y si está activo."""

    class Meta:
        model = Usuario
        fields = ('first_name', 'last_name', 'email', 'telefono', 'rol', 'is_active')
        labels = {'first_name': 'Nombre', 'last_name': 'Apellido', 'is_active': 'Activo'}
