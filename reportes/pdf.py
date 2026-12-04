"""PDF del reporte del taller (mismos datos que la pantalla de reportes)."""
from reportlab.lib.units import cm

from comun.pdf import DocumentoPdf, dinero, fecha


def pdf_resumen(m):
    pdf = DocumentoPdf('Reporte del taller', f'Del {fecha(m["desde"])} al {fecha(m["hasta"])}')
    pdf.titulo('Resumen del período')
    promedio = m['dias_promedio'] if m['dias_promedio'] is not None else '—'
    pdf.datos([('Órdenes creadas', m['creadas']), ('Finalizadas', m['finalizadas']),
               ('Entregadas', m['entregadas']), ('Canceladas', m['canceladas']),
               ('Días promedio de reparación', promedio), ('Abiertas hoy', m['abiertas_hoy'])])

    c = m['costos']
    pdf.titulo('Costos de las órdenes finalizadas')
    pdf.tabla(['Concepto', 'Importe'], [
        ['Mano de obra', dinero(c['mano_obra'])],
        ['Repuestos (precio de venta)', dinero(c['repuestos'])],
        ['   costo de bodega', dinero(c['repuestos_costo'])],
        ['   margen en repuestos', dinero(c['margen_repuestos'])],
        ['Otros cargos', dinero(c['otros'])],
        ['Total trabajado', dinero(c['total'])],
        ['Absorbido por garantía (no se cobra)', dinero(c['garantia'])],
    ], derecha=[1], anchos=[13 * cm, 4 * cm], total=['Cobrado a clientes', dinero(c['a_cobrar'])])

    k = m['cotizaciones']
    pdf.titulo('Cotizaciones')
    tasa = f'{k["tasa_aprobacion"]} %' if k['tasa_aprobacion'] is not None else '—'
    pdf.datos([('Emitidas', k['emitidas']), ('Aprobadas', k['aprobadas']), ('Rechazadas', k['rechazadas']),
               ('Pendientes', k['pendientes']), ('Tasa de aprobación', tasa)])

    pdf.titulo('Órdenes creadas por estado')
    pdf.tabla(['Estado', 'Órdenes'], [[t, n] for t, n in m['por_estado']], derecha=[1], anchos=[13 * cm, 4 * cm])

    pdf.titulo('Severidad, prioridad y cobertura')
    filas = ([[f'Severidad: {t}', n] for t, n in m['por_severidad']] + [[f'Prioridad: {t}', n] for t, n in m['por_prioridad']]
             + [[t, n] for t, n in m['por_cobertura']])
    pdf.tabla(['Clasificación', 'Órdenes'], filas, derecha=[1], anchos=[13 * cm, 4 * cm])

    pdf.titulo('Horas por técnico')
    pdf.tabla(['Técnico', 'Órdenes', 'Horas', 'Importe'],
              [[t['nombre'], t['ordenes'], t['total_horas'], dinero(t['total_importe'])] for t in m['por_tecnico']],
              derecha=[1, 2, 3], anchos=[8 * cm, 3 * cm, 3 * cm, 3 * cm])

    pdf.titulo('Repuestos más usados')
    pdf.tabla(['Repuesto', 'Cantidad'], [[f'{r["repuesto__codigo"]} · {r["repuesto__nombre"]}', r['cantidad']] for r in m['top_repuestos']],
              derecha=[1], anchos=[13 * cm, 4 * cm])

    pdf.titulo('Equipos con más órdenes')
    pdf.tabla(['Equipo', 'Órdenes'], [[f'{e["equipo__codigo_interno"]} · {e["equipo__marca"]} {e["equipo__modelo"]}', e['n']]
                                      for e in m['top_equipos']], derecha=[1], anchos=[13 * cm, 4 * cm])
    return pdf.respuesta(f'reporte_{m["desde"]}_{m["hasta"]}.pdf')
