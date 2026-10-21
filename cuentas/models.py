"""Usuarios y roles (tablas `usuarios` y `roles`).

Relación: 1 rol -> muchos usuarios.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models

from . import permisos


class Rol(models.Model):
    """Tipo de usuario del sistema (Administrador, Técnico, Supervisor...)."""

    codigo = models.CharField('código', max_length=20, unique=True, choices=permisos.ROLES)
    nombre = models.CharField(max_length=50, unique=True)
    descripcion = models.CharField('descripción', max_length=200, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'roles'
        ordering = ['nombre']
        verbose_name = 'rol'
        verbose_name_plural = 'roles'

    def __str__(self):
        return self.nombre


class Usuario(AbstractUser):
    """Usuario de acceso al sistema. Pertenece a un rol que define sus permisos."""

    email = models.EmailField('correo electrónico', unique=True)
    telefono = models.CharField('teléfono', max_length=30, blank=True)
    rol = models.ForeignKey(
        Rol, on_delete=models.PROTECT, related_name='usuarios', null=True, blank=True,
        verbose_name='rol',
    )

    class Meta:
        db_table = 'usuarios'
        ordering = ['username']
        verbose_name = 'usuario'
        verbose_name_plural = 'usuarios'

    @property
    def nombre_completo(self):
        return self.get_full_name() or self.username

    @property
    def activo_texto(self):
        return 'Sí' if self.is_active else 'No'

    @property
    def activo_clase(self):
        """Color del distintivo (badge) en los listados."""
        return 'success' if self.is_active else 'secondary'

    @property
    def es_admin(self):
        return self.is_superuser or (self.rol_id is not None and self.rol.codigo == permisos.ADMIN)

    def puede(self, modulo, accion='ver'):
        return permisos.tiene_permiso(self, modulo, accion)

    def save(self, *args, **kwargs):
        # Un superusuario (createsuperuser) siempre es Administrador.
        if self.is_superuser and self.rol_id is None:
            self.rol, _ = Rol.objects.get_or_create(
                codigo=permisos.ADMIN, defaults={'nombre': 'Administrador'}
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nombre_completo
