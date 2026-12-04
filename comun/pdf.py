"""Generador de PDF común (reportlab): encabezado, secciones, tablas y pie de página.

Uso:
    pdf = DocumentoPdf('Orden de trabajo OT-0001', 'Equipo TR-1')
    pdf.titulo('Datos'); pdf.datos([('Cliente', 'Finca A')]); pdf.tabla(['A', 'B'], filas, derecha=[1])
    return pdf.respuesta('OT-0001.pdf')
"""
from decimal import Decimal
from io import BytesIO

from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape

VERDE = colors.HexColor('#15803d')
VERDE_CLARO = colors.HexColor('#dcfce7')
GRIS = colors.HexColor('#64748b')
BORDE = colors.HexColor('#cbd5e1')

_estilos = getSampleStyleSheet()
NORMAL = ParagraphStyle('n', parent=_estilos['Normal'], fontSize=9, leading=12)
CELDA = ParagraphStyle('c', parent=NORMAL, fontSize=8.5, leading=11)
TITULO = ParagraphStyle('t', parent=_estilos['Heading2'], fontSize=11, textColor=VERDE,
                        spaceBefore=10, spaceAfter=4)


def dinero(valor):
    """B/. 1,234.50"""
    return f'B/. {Decimal(valor or 0):,.2f}'


def fecha(valor, hora=False):
    if not valor:
        return '—'
    if hasattr(valor, 'hour'):
        valor = timezone.localtime(valor)
        return f'{valor:%d/%m/%Y %H:%M}' if hora else f'{valor:%d/%m/%Y}'
    return f'{valor:%d/%m/%Y}'


def _p(texto, estilo=CELDA):
    return Paragraph(escape('' if texto is None else str(texto)).replace('\n', '<br/>'), estilo)


class DocumentoPdf:
    def __init__(self, titulo, subtitulo=''):
        self.titulo_doc, self.subtitulo = titulo, subtitulo
        self.partes = []

    # ---- contenido ----
    def titulo(self, texto):
        self.partes.append(Paragraph(escape(texto), TITULO))

    def parrafo(self, texto):
        self.partes.append(_p(texto, NORMAL))

    def espacio(self, alto=0.3):
        self.partes.append(Spacer(1, alto * cm))

    def datos(self, pares, columnas=2):
        """Pares (etiqueta, valor) en una cuadrícula de `columnas` bloques."""
        celdas = [[_p(e, ParagraphStyle('e', parent=CELDA, textColor=GRIS)), _p(v)] for e, v in pares]
        filas = []
        for i in range(0, len(celdas), columnas):
            fila = []
            for c in celdas[i:i + columnas]:
                fila += c
            fila += [''] * (columnas * 2 - len(fila))
            filas.append(fila)
        ancho = 17 * cm / columnas
        t = Table(filas, colWidths=[ancho * 0.38, ancho * 0.62] * columnas)
        t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                               ('TOPPADDING', (0, 0), (-1, -1), 3), ('LINEBELOW', (0, 0), (-1, -1), 0.25, BORDE)]))
        self.partes.append(t)

    def tabla(self, encabezado, filas, derecha=(), anchos=None, total=None):
        """`derecha`: índices de columnas numéricas. `total`: fila final opcional en negrita."""
        negro = ParagraphStyle('h', parent=CELDA, textColor=colors.white, fontName='Helvetica-Bold')
        der = ParagraphStyle('d', parent=CELDA, alignment=2)
        der_neg = ParagraphStyle('dh', parent=negro, alignment=2)
        datos = [[_p(h, der_neg if i in derecha else negro) for i, h in enumerate(encabezado)]]
        if not filas:
            datos.append([_p('Sin registros.')] + [''] * (len(encabezado) - 1))
        for f in filas:
            datos.append([_p(v, der if i in derecha else CELDA) for i, v in enumerate(f)])
        if total:
            bold = ParagraphStyle('b', parent=CELDA, fontName='Helvetica-Bold')
            bold_d = ParagraphStyle('bd', parent=bold, alignment=2)
            datos.append([_p(v, bold_d if i in derecha else bold) for i, v in enumerate(total)])
        t = Table(datos, colWidths=anchos, repeatRows=1)
        estilo = [('BACKGROUND', (0, 0), (-1, 0), VERDE), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                  ('GRID', (0, 0), (-1, -1), 0.25, BORDE), ('TOPPADDING', (0, 0), (-1, -1), 3),
                  ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                  ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')])]
        if total:
            estilo.append(('BACKGROUND', (0, -1), (-1, -1), VERDE_CLARO))
        t.setStyle(TableStyle(estilo))
        self.partes.append(t)

    def firmas(self, *etiquetas):
        """Líneas de firma en fila, con la etiqueta debajo de cada una."""
        centro = ParagraphStyle('f', parent=CELDA, alignment=1, textColor=GRIS)
        t = Table([[''] * len(etiquetas), [_p(e, centro) for e in etiquetas]],
                  colWidths=[17 * cm / len(etiquetas)] * len(etiquetas), rowHeights=[1.8 * cm, None])
        t.setStyle(TableStyle([('LINEABOVE', (0, 1), (-1, 1), 0.6, GRIS)] +
                              [('LEFTPADDING', (i, 0), (i, -1), 14) for i in range(len(etiquetas))]))
        self.partes.append(t)

    # ---- salida ----
    def _pagina(self, lienzo, doc):
        lienzo.saveState()
        ancho, alto = A4
        lienzo.setFillColor(VERDE)
        lienzo.rect(0, alto - 1.6 * cm, ancho, 1.6 * cm, stroke=0, fill=1)
        lienzo.setFillColor(colors.white)
        lienzo.setFont('Helvetica-Bold', 14)
        lienzo.drawString(2 * cm, alto - 1.0 * cm, 'LeZehiAgro')
        lienzo.setFont('Helvetica', 9)
        lienzo.drawRightString(ancho - 2 * cm, alto - 1.0 * cm, self.titulo_doc)
        lienzo.setFillColor(GRIS)
        lienzo.setFont('Helvetica', 8)
        if self.subtitulo:
            lienzo.drawString(2 * cm, alto - 2.1 * cm, self.subtitulo)
        lienzo.drawString(2 * cm, 1.1 * cm, f'Generado el {timezone.localtime():%d/%m/%Y %H:%M}')
        lienzo.drawRightString(ancho - 2 * cm, 1.1 * cm, f'Página {doc.page}')
        lienzo.restoreState()

    def respuesta(self, nombre_archivo, descargar=False):
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                                topMargin=2.6 * cm, bottomMargin=1.8 * cm, title=self.titulo_doc,
                                author='LeZehiAgro')
        doc.build(self.partes, onFirstPage=self._pagina, onLaterPages=self._pagina)
        r = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        disposicion = 'attachment' if descargar else 'inline'
        r['Content-Disposition'] = f'{disposicion}; filename="{nombre_archivo}"'
        return r
