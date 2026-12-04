"""PDF de la orden de trabajo y de sus cotizaciones."""
from reportlab.lib.units import cm
from comun.pdf import DocumentoPdf, dinero, fecha


def _cabecera(pdf, orden):
    e, c = orden.equipo, orden.equipo.cliente
    pdf.datos([
        ('Orden', orden.numero), ('Estado', orden.get_estado_display()),
        ('Cliente', c.nombre), ('Teléfono', getattr(c, 'telefono', '') or '—'),
        ('Equipo', f'{e.codigo_interno} · {e.marca} {e.modelo}'), ('N.º de serie', e.numero_serie),
        ('Ingreso del equipo', fecha(orden.fecha_ingreso)), ('Prioridad', orden.get_prioridad_display()),
        ('Cobertura', orden.get_tipo_cobertura_display()),
        ('Garantía', str(orden.garantia) if orden.garantia_id else '—'),
    ])


def pdf_orden(orden):
    pdf = DocumentoPdf(f'Orden de trabajo {orden.numero}', f'{orden.equipo.codigo_interno} · {orden.equipo.cliente.nombre}')
    _cabecera(pdf, orden)

    pdf.titulo('Falla y diagnóstico')
    pdf.datos([
        ('Falla reportada', orden.falla_reportada), ('Diagnóstico', orden.diagnostico or '—'),
        ('Causa probable', orden.causa_probable or '—'),
        ('Severidad', orden.get_severidad_display() if orden.severidad else '—'),
        ('Condición del equipo', orden.get_condicion_equipo_display() if orden.condicion_equipo else '—'),
        ('Programada', f'{orden.programada_texto}'),
    ], columnas=1)

    pdf.titulo('Técnicos asignados')
    pdf.tabla(['Técnico', 'Asignado'], [[a.tecnico.get_full_name() or a.tecnico.username, fecha(a.fecha_asignacion, True)]
                                        for a in orden.asignaciones.select_related('tecnico')], anchos=[11 * cm, 6 * cm])

    pdf.titulo('Cotizaciones')
    pdf.tabla(['Cotización', 'Total', 'Válida hasta', 'Estado'],
              [[c.numero_texto, dinero(c.total), fecha(c.valida_hasta), c.get_estado_display()] for c in orden.cotizaciones.all()],
              derecha=[1], anchos=[4 * cm, 4 * cm, 4 * cm, 5 * cm])

    pdf.titulo('Repuestos consumidos')
    consumos = orden.consumos_vigentes
    pdf.tabla(['Código', 'Repuesto', 'Cant.', 'Precio', 'Subtotal'],
              [[c.repuesto.codigo, c.repuesto.nombre, c.cantidad, dinero(c.precio_unitario), dinero(c.subtotal)] for c in consumos],
              derecha=[2, 3, 4], anchos=[2.5 * cm, 7 * cm, 2 * cm, 2.5 * cm, 3 * cm],
              total=['', 'Total repuestos', '', '', dinero(orden.costo_repuestos)])

    pdf.titulo('Mano de obra')
    pdf.tabla(['Trabajo', 'Técnico', 'Horas', 'Tarifa', 'Subtotal'],
              [[m.descripcion, m.tecnico.get_full_name() or m.tecnico.username, m.horas, dinero(m.tarifa_hora), dinero(m.subtotal)]
               for m in orden.mano_obra.select_related('tecnico')],
              derecha=[2, 3, 4], anchos=[6 * cm, 4 * cm, 1.8 * cm, 2.6 * cm, 2.6 * cm],
              total=['Total mano de obra', '', '', '', dinero(orden.costo_mano_obra)])

    pdf.titulo('Otros cargos')
    pdf.tabla(['Concepto', 'Monto'], [[o.descripcion, dinero(o.monto)] for o in orden.otros_cargos.all()],
              derecha=[1], anchos=[13 * cm, 4 * cm], total=['Total otros cargos', dinero(orden.total_otros_cargos)])

    pdf.titulo('Resumen de costos')
    pdf.tabla(['Concepto', 'Importe'], [
        ['Mano de obra', dinero(orden.costo_mano_obra)], ['Repuestos', dinero(orden.costo_repuestos)],
        ['Otros cargos', dinero(orden.total_otros_cargos)], ['Total de la orden', dinero(orden.total_orden)],
    ], derecha=[1], anchos=[13 * cm, 4 * cm],
        total=['A cobrar al cliente' + (' (garantía: no se cobra)' if orden.es_garantia else ''), dinero(orden.total_a_cobrar)])

    if orden.cierre:
        k = orden.cierre
        pdf.titulo('Cierre técnico')
        pdf.datos([('Trabajo realizado', k.trabajo_realizado), ('Resultado de pruebas', k.resultado_pruebas),
                   ('Prueba satisfactoria', 'Sí' if k.pruebas_ok else 'No'), ('Recomendaciones', k.recomendaciones or '—')],
                  columnas=1)
    if orden.acta_entrega:
        a = orden.acta_entrega
        pdf.titulo('Entrega al cliente')
        pdf.datos([('Recibido por', a.recibido_por), ('Documento', a.documento_recibe),
                   ('Conforme', 'Sí' if a.conforme else 'No'), ('Fecha', fecha(a.fecha, True)),
                   ('Total cobrado', dinero(a.total_cobrado)), ('Observaciones', a.observaciones or '—')])
    return pdf.respuesta(f'{orden.numero}.pdf')


def pdf_cotizacion(cotizacion):
    orden = cotizacion.orden
    pdf = DocumentoPdf(f'Cotización {cotizacion.numero_texto}', f'Orden {orden.numero} · {orden.equipo.cliente.nombre}')
    _cabecera(pdf, orden)
    pdf.titulo('Trabajos que se cotizan')
    pdf.parrafo(cotizacion.detalle)
    pdf.titulo('Valores estimados')
    pdf.tabla(['Concepto', 'Importe'], [
        ['Mano de obra', dinero(cotizacion.mano_obra)], ['Repuestos', dinero(cotizacion.repuestos)],
        ['Otros cargos', dinero(cotizacion.otros_cargos)],
    ], derecha=[1], anchos=[13 * cm, 4 * cm], total=['TOTAL ESTIMADO', dinero(cotizacion.total)])
    pdf.titulo('Condiciones')
    pdf.datos([('Fecha de emisión', fecha(cotizacion.fecha_emision)), ('Válida hasta', fecha(cotizacion.valida_hasta)),
               ('Estado', cotizacion.get_estado_display()),
               ('Respuesta del cliente', f'{cotizacion.respondida_por} · {fecha(cotizacion.respondida_en, True)}'
                if cotizacion.respondida_por else '—'),
               ('Observación', cotizacion.respuesta_nota or '—')])
    pdf.parrafo('Los valores son estimados; el total final se calcula con lo realmente trabajado.')
    pdf.espacio(1.5)
    pdf.parrafo('Aprobado por: ______________________   Firma: ______________________   Fecha: ____________')
    return pdf.respuesta(f'{cotizacion.numero_texto}.pdf')


def pdf_acta(orden):
    """Acta de entrega: la misma información de la hoja imprimible, con espacio para firmas."""
    a = orden.acta_entrega
    pdf = DocumentoPdf(f'Acta de entrega {orden.numero}', f'{orden.equipo.codigo_interno} · {orden.equipo.cliente.nombre}')
    pdf.titulo('Acta de entrega de equipo')
    pdf.parrafo(f'Orden {orden.numero} · entregada el {fecha(a.fecha, True)}')
    pares = [('Cliente', orden.equipo.cliente.nombre),
             ('Equipo', f'{orden.equipo.codigo_interno} · {orden.equipo.marca} {orden.equipo.modelo} · serie {orden.equipo.numero_serie}'),
             ('Falla reportada', orden.falla_reportada)]
    if orden.cierre:
        pares += [('Trabajo realizado', orden.cierre.trabajo_realizado),
                  ('Resultado de las pruebas', orden.cierre.resultado_pruebas)]
        if orden.cierre.recomendaciones:
            pares.append(('Recomendaciones', orden.cierre.recomendaciones))
    pares += [('Cobertura', orden.get_tipo_cobertura_display()), ('Total a cobrar', dinero(a.total_cobrado)),
              ('Recibe el equipo', f'{a.recibido_por} · documento {a.documento_recibe}'),
              ('Conformidad', 'El cliente está conforme con el trabajo.' if a.conforme
               else 'El cliente deja constancia de reparos.')]
    if a.observaciones:
        pares.append(('Observaciones', a.observaciones))
    pares.append(('Entregó', a.entregada_por.get_full_name() or a.entregada_por.username if a.entregada_por else '—'))
    pdf.datos(pares, columnas=1)
    pdf.espacio(1)
    pdf.firmas('Firma de quien recibe', 'Firma del taller')
    return pdf.respuesta(f'Acta_{orden.numero}.pdf')
