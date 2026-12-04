"""Validación de los archivos de evidencia (fotos y PDF).

No se confía en el nombre ni en el tipo que declara el navegador: se revisa la extensión
permitida, el tamaño y los primeros bytes del archivo (su «firma» real).
"""
import os

from django.core.exceptions import ValidationError

TAMANO_MAXIMO = 5 * 1024 * 1024  # 5 MB
EXTENSIONES_IMAGEN = ('.jpg', '.jpeg', '.png', '.webp')
EXTENSIONES_PERMITIDAS = EXTENSIONES_IMAGEN + ('.pdf',)


def _firma_valida(extension, cabecera):
    if extension in ('.jpg', '.jpeg'):
        return cabecera.startswith(b'\xff\xd8\xff')
    if extension == '.png':
        return cabecera.startswith(b'\x89PNG\r\n\x1a\n')
    if extension == '.webp':
        return cabecera[:4] == b'RIFF' and cabecera[8:12] == b'WEBP'
    if extension == '.pdf':
        return cabecera.startswith(b'%PDF-')
    return False


def validar_archivo_evidencia(archivo):
    extension = os.path.splitext(archivo.name)[1].lower()
    if extension not in EXTENSIONES_PERMITIDAS:
        raise ValidationError('Solo se aceptan fotos (JPG, PNG, WEBP) o documentos PDF.')
    if archivo.size > TAMANO_MAXIMO:
        raise ValidationError(f'El archivo pesa {archivo.size / 1024 / 1024:.1f} MB; el máximo es 5 MB.')
    if archivo.size == 0:
        raise ValidationError('El archivo está vacío.')
    posicion = archivo.tell() if hasattr(archivo, 'tell') else 0
    archivo.seek(0)
    cabecera = archivo.read(12)
    archivo.seek(posicion if posicion else 0)
    if not _firma_valida(extension, cabecera):
        raise ValidationError('El contenido del archivo no corresponde a su extensión.')
