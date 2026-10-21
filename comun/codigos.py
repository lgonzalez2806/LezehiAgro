"""Generación de códigos internos automáticos (EQ-0001, REP-0001...)."""


def siguiente_codigo(modelo, campo, prefijo, ancho=4):
    """Devuelve el próximo código libre: prefijo + número consecutivo con ceros a la izquierda.

    Toma el mayor número ya usado con ese prefijo y le suma 1, así nunca choca con un código
    existente aunque haya huecos por registros borrados (si se borra el de número más alto,
    ese número se vuelve a usar). Los códigos que no siguen el formato se ignoran.
    """
    mayor = 0
    usados = modelo.objects.filter(**{f'{campo}__startswith': prefijo}).values_list(campo, flat=True)
    for valor in usados:
        sufijo = valor[len(prefijo):]
        if sufijo.isdigit():
            mayor = max(mayor, int(sufijo))
    return f'{prefijo}{mayor + 1:0{ancho}d}'
