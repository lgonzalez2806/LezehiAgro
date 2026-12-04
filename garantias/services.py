"""Regla de negocio: validar una garantía ANTES de marcar una reparación como garantía."""


def verificar_garantia(garantia, equipo, fecha):
    """Devuelve la lista de motivos por los que la garantía NO aplica (vacía = aplica).

    Se comprueba:
    1. Equipo cubierto: la garantía pertenece a ese equipo.
    2. Que la garantía esté activa (no anulada).
    3. Vigencia: la `fecha` (ingreso del equipo al taller) cae entre el inicio y el fin.
    4. Condiciones registradas: la garantía tiene sus condiciones escritas.
    """
    problemas = []
    if garantia.equipo_id != equipo.pk:
        problemas.append(f'La garantía es del equipo {garantia.equipo.codigo_interno}, '
                         f'no cubre a {equipo.codigo_interno}.')
    if not garantia.activa:
        problemas.append('La garantía está anulada (inactiva).')
    if fecha < garantia.fecha_inicio:
        problemas.append(f'La garantía inicia el {garantia.fecha_inicio:%d/%m/%Y}, '
                         f'después de la fecha de ingreso ({fecha:%d/%m/%Y}).')
    elif fecha > garantia.fecha_fin:
        problemas.append(f'La garantía venció el {garantia.fecha_fin:%d/%m/%Y}; '
                         f'la fecha de ingreso es {fecha:%d/%m/%Y}.')
    if not (garantia.condiciones or '').strip():
        problemas.append('La garantía no tiene condiciones registradas.')
    return problemas
