"""Recuerda la petición en curso para saber QUIÉN hace cada cambio (sin pasar el usuario a mano)."""
from contextvars import ContextVar

peticion_actual = ContextVar('auditoria_peticion', default=None)


class AuditoriaMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        marca = peticion_actual.set(request)
        try:
            return self.get_response(request)
        finally:
            peticion_actual.reset(marca)
