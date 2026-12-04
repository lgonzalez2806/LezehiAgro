"""Módulo Órdenes de trabajo: lista, ficha de la orden y las acciones sobre ella.

Permisos (cuentas/permisos.py, módulo `ordenes`):
- `ver`       : todos los roles.
- `gestionar` : Administrador y Supervisor (crear, asignar técnicos, cotizar, entregar, cancelar).
- `operar`    : Administrador y Técnico (diagnóstico, repuestos, horas, cierre técnico, avance del trabajo).
  Un Técnico solo opera las órdenes en las que está asignado.
- Las evidencias (fotos y PDF) las suben quien opera la orden y quien la gestiona.
"""
import mimetypes

from django.contrib import messages
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.functional import cached_property
from django.views import View
from django.urls import reverse
from django.views.generic import DetailView

from comun.vistas import CrearBase, EditarBase, ListaBase, PermisoMixin
from cuentas.permisos import ADMIN, tiene_permiso

from . import pdf, services
from .forms import (AsignacionForm, CargoForm, CierreTecnicoForm, ConsumoForm, CotizacionForm,
                    DiagnosticoForm, EntregaForm, EvidenciaForm, ManoObraForm, OrdenForm,
                    RespuestaCotizacionForm, TarifaForm)
from .models import (Asignacion, ConsumoRepuesto, Cotizacion, Evidencia, ManoObra, OrdenTrabajo,
                     OtroCargo, Tarifa)
from .services import ErrorOrden

Estado = OrdenTrabajo.Estado


def puede_operar(usuario, orden):
    """Operar = tener el permiso `operar` y, si es Técnico, estar asignado a la orden."""
    if not tiene_permiso(usuario, 'ordenes', 'operar'):
        return False
    if usuario.is_superuser or usuario.rol.codigo == ADMIN:
        return True
    return orden.asignaciones.filter(tecnico=usuario).exists()


def puede_evidenciar(usuario, orden):
    """Subir o quitar evidencias: quien opera la orden o quien la gestiona."""
    return puede_operar(usuario, orden) or tiene_permiso(usuario, 'ordenes', 'gestionar')


# ------------------------------------------------------------------ lista, ficha, alta y edición
class OrdenLista(ListaBase):
    modulo = 'ordenes'
    queryset = OrdenTrabajo.objects.select_related('equipo__cliente')
    titulo = 'Órdenes de trabajo'
    columnas = (
        ('Orden', 'numero'), ('Equipo', 'equipo'), ('Cliente', 'equipo.cliente'),
        ('Prioridad', 'get_prioridad_display', 'prioridad_clase'),
        ('Cobertura', 'get_tipo_cobertura_display', 'cobertura_clase'),
        ('Programada', 'programada_texto'),
        ('Estado', 'get_estado_display', 'estado_clase'),
    )
    campos_busqueda = ('numero', 'equipo__codigo_interno', 'equipo__marca', 'equipo__cliente__nombre',
                       'falla_reportada')
    campo_filtro = 'estado'
    etiqueta_filtro = 'Estado'
    opciones_filtro = (('abiertas', 'Solo abiertas'), ('mias', 'Mis órdenes'), *Estado.choices)
    url_detalle = 'ordenes:detalle'
    url_nuevo = 'ordenes:crear'
    texto_nuevo = 'Nueva orden'

    def aplicar_filtro(self, queryset, valor):
        if valor == 'abiertas':
            return queryset.filter(estado__in=OrdenTrabajo.ABIERTAS)
        if valor == 'mias':
            return queryset.filter(asignaciones__tecnico=self.request.user)
        return queryset.filter(estado=valor)


class OrdenDetalle(PermisoMixin, DetailView):
    modulo = 'ordenes'
    queryset = OrdenTrabajo.objects.select_related('equipo__cliente', 'garantia', 'creada_por')
    template_name = 'ordenes/detalle.html'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        orden, usuario = self.object, self.request.user
        gestiona = tiene_permiso(usuario, 'ordenes', 'gestionar')
        opera = puede_operar(usuario, orden)
        acciones = []
        for nuevo in services.TRANSICIONES[orden.estado]:
            if (gestiona if nuevo in services.SOLO_GESTION else opera):
                acciones.append({
                    'estado': nuevo,
                    'texto': services.etiqueta_paso(orden.estado, nuevo),
                    'clase': 'btn-peligro' if nuevo == Estado.CANCELADA
                    else 'btn-gris' if nuevo in (Estado.EN_DIAGNOSTICO, Estado.EN_REPARACION)
                    and orden.estado in (Estado.ESPERANDO_APROBACION, Estado.EN_PRUEBA)
                    else 'btn-primario',
                    'pide_nota': nuevo == Estado.CANCELADA,
                    # Entregar no es un botón simple: abre el acta de entrega.
                    'url': reverse('ordenes:entregar', args=[orden.pk]) if nuevo == Estado.ENTREGADA else '',
                })
        flujo = [Estado.BORRADOR, Estado.ASIGNADA, Estado.EN_DIAGNOSTICO, Estado.ESPERANDO_APROBACION,
                 Estado.EN_REPARACION, Estado.EN_PRUEBA, Estado.FINALIZADA, Estado.ENTREGADA]
        posicion = flujo.index(orden.estado) if orden.estado in flujo else -1
        pasos = [{'texto': Estado(e).label,
                  'situacion': 'actual' if e == orden.estado else 'hecho' if i < posicion else 'pendiente'}
                 for i, e in enumerate(flujo)]
        contexto.update(
            gestiona=gestiona, opera=opera, acciones=acciones, pasos=pasos,
            asignaciones=orden.asignaciones.select_related('tecnico'),
            cotizaciones=orden.cotizaciones.all(),
            consumos=orden.consumos.select_related('repuesto', 'kardex'),
            horas=orden.mano_obra.select_related('tecnico'),
            cargos=orden.otros_cargos.all(),
            cambios=orden.cambios.select_related('usuario'),
            cotizacion_pendiente=orden.cotizacion_pendiente,
            evidencias=orden.evidencias.select_related('subido_por'),
            puede_evidenciar=puede_evidenciar(usuario, orden),
            cierre=orden.cierre,
            acta=orden.acta_entrega,
        )
        return contexto


class OrdenCrear(CrearBase):
    modulo = 'ordenes'
    model = OrdenTrabajo
    form_class = OrdenForm
    titulo = 'Nueva orden de trabajo'
    url_cancelar = 'ordenes:lista'

    def get_initial(self):
        # Permite llegar desde la ficha del equipo: /ordenes/nueva/?equipo=<id>
        inicial = super().get_initial()
        if self.request.GET.get('equipo'):
            inicial['equipo'] = self.request.GET['equipo']
        return inicial

    def form_valid(self, form):
        form.instance.creada_por = self.request.user
        return super().form_valid(form)

    def get_success_message(self, cleaned_data):
        return f'Orden {self.object.numero} creada en estado Borrador. Asigna uno o más técnicos.'


class OrdenEditar(EditarBase):
    modulo = 'ordenes'
    model = OrdenTrabajo
    form_class = OrdenForm
    titulo = 'Editar orden de trabajo'
    success_message = 'Orden actualizada.'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['url_cancelar'] = self.object.get_absolute_url()
        return contexto

    def _cerrada(self):
        self.object = self.get_object()
        if not self.object.editable:
            messages.error(self.request, 'Una orden finalizada, entregada o cancelada no se edita.')
            return redirect(self.object)
        return None

    def get(self, request, *args, **kwargs):
        return self._cerrada() or super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        return self._cerrada() or super().post(request, *args, **kwargs)


# ------------------------------------------------------------------ acciones sobre una orden
class AccionOrden(PermisoMixin, View):
    """Base de las acciones con formulario: GET lo muestra, POST lo guarda.

    Cada acción declara: `accion` (permiso), `form_class`, `titulo`, `mensaje` y `guardar()`.
    """

    modulo = 'ordenes'
    accion = 'gestionar'
    form_class = None
    titulo = ''
    texto_boton = '✔ Guardar'
    mensaje = 'Guardado.'
    template_name = 'ordenes/accion.html'

    @cached_property
    def orden(self):
        return get_object_or_404(OrdenTrabajo.objects.select_related('equipo'), pk=self.kwargs['pk'])

    def avisar_si_no_puede(self):
        """Devuelve una respuesta (redirección) si la acción no está permitida; si no, None."""
        if not self.permitido():
            messages.error(self.request, 'Solo un técnico asignado a la orden puede registrar esto.')
            return redirect(self.orden)
        motivo = self.motivo_bloqueo()
        if motivo:
            messages.error(self.request, motivo)
            return redirect(self.orden)
        return None

    def permitido(self):
        """Además del permiso del módulo: operar exige ser Administrador o técnico asignado."""
        return self.accion != 'operar' or puede_operar(self.request.user, self.orden)

    def motivo_bloqueo(self):
        return None

    def kwargs_formulario(self):
        return {}

    def get(self, request, *args, **kwargs):
        return self.avisar_si_no_puede() or self.mostrar(self.form_class(**self.kwargs_formulario()))

    def post(self, request, *args, **kwargs):
        respuesta = self.avisar_si_no_puede()
        if respuesta:
            return respuesta
        form = self.form_class(request.POST, request.FILES, **self.kwargs_formulario())
        if form.is_valid():
            try:
                self.guardar(form)
            except ErrorOrden as error:
                form.add_error(None, str(error))
            else:
                messages.success(request, self.mensaje)
                return redirect(self.orden)
        return self.mostrar(form)

    def mostrar(self, form):
        return render(self.request, self.template_name, {
            'orden': self.orden, 'form': form, 'titulo': self.titulo,
            'texto_boton': self.texto_boton, 'ayuda': self.ayuda()})

    def ayuda(self):
        return ''


class AsignarTecnico(AccionOrden):
    form_class = AsignacionForm
    titulo = 'Asignar técnico'
    mensaje = 'Técnico asignado.'

    def kwargs_formulario(self):
        return {'orden': self.orden}

    def ayuda(self):
        return (f'Horario de la orden: {self.orden.programada_texto} a '
                f'{self.orden.fin_programado:%d/%m/%Y %H:%M}. No se asigna a un técnico que ya '
                f'tenga otra orden activa en ese horario.')

    def guardar(self, form):
        services.asignar_tecnico(self.orden, form.cleaned_data['tecnico'], self.request.user)


class RegistrarDiagnostico(AccionOrden):
    accion = 'operar'
    form_class = DiagnosticoForm
    titulo = 'Registrar diagnóstico'
    mensaje = 'Diagnóstico guardado.'

    def motivo_bloqueo(self):
        if self.orden.estado != Estado.EN_DIAGNOSTICO:
            return 'El diagnóstico se registra mientras la orden está «En diagnóstico».'

    def kwargs_formulario(self):
        return {'instance': self.orden}

    def guardar(self, form):
        form.save()


class CrearCotizacion(AccionOrden):
    form_class = CotizacionForm
    titulo = 'Nueva cotización'
    mensaje = 'Cotización creada. Envía la orden a aprobación del cliente.'

    def motivo_bloqueo(self):
        if self.orden.es_garantia:
            return 'Las reparaciones en garantía no llevan cotización.'
        if self.orden.estado != Estado.EN_DIAGNOSTICO:
            return 'Solo se cotiza mientras la orden está en diagnóstico.'

    def guardar(self, form):
        datos = {campo: form.cleaned_data[campo] for campo in form.fields}
        services.crear_cotizacion(self.orden, usuario=self.request.user, **datos)


class ResponderCotizacion(AccionOrden):
    form_class = RespuestaCotizacionForm
    titulo = 'Respuesta del cliente a la cotización'

    @cached_property
    def cotizacion(self):
        return get_object_or_404(Cotizacion, pk=self.kwargs['cotizacion_pk'], orden=self.orden)

    def motivo_bloqueo(self):
        if self.cotizacion.estado != Cotizacion.Estado.PENDIENTE:
            return 'Esta cotización ya tiene respuesta.'

    def ayuda(self):
        c = self.cotizacion
        return (f'{c.numero_texto} · total {c.total} · válida hasta {c.valida_hasta:%d/%m/%Y}. '
                f'Sin aprobación del cliente no se puede iniciar la reparación.')

    def guardar(self, form):
        datos = form.cleaned_data
        aprobar = datos['decision'] == 'APROBAR'
        services.responder_cotizacion(self.cotizacion, aprobar, datos['respondida_por'],
                                      datos['nota'], self.request.user)
        self.mensaje = 'Cotización aprobada.' if aprobar else 'Cotización rechazada.'


class ConsumirRepuesto(AccionOrden):
    accion = 'operar'
    form_class = ConsumoForm
    titulo = 'Consumir repuesto'
    mensaje = 'Repuesto descontado del inventario y vinculado a la orden.'

    def motivo_bloqueo(self):
        if not self.orden.admite_costos:
            return 'Solo se consumen repuestos en diagnóstico, reparación o prueba.'

    def guardar(self, form):
        services.consumir_repuesto(self.orden, form.cleaned_data['repuesto'],
                                   form.cleaned_data['cantidad'], self.request.user)


class RegistrarHoras(AccionOrden):
    accion = 'operar'
    form_class = ManoObraForm
    titulo = 'Registrar mano de obra'
    mensaje = 'Horas registradas con la tarifa actual.'

    def motivo_bloqueo(self):
        if not self.orden.admite_costos:
            return 'Solo se registran horas en diagnóstico, reparación o prueba.'

    def kwargs_formulario(self):
        return {'orden': self.orden}

    def guardar(self, form):
        d = form.cleaned_data
        services.registrar_horas(self.orden, d['tecnico'], d['descripcion'], d['horas'], d['tarifa'])


class AgregarCargo(AccionOrden):
    accion = 'operar'
    form_class = CargoForm
    titulo = 'Agregar otro cargo'
    mensaje = 'Cargo agregado.'

    def motivo_bloqueo(self):
        if not self.orden.admite_costos:
            return 'Solo se agregan cargos en diagnóstico, reparación o prueba.'

    def guardar(self, form):
        services.agregar_cargo(self.orden, form.cleaned_data['descripcion'], form.cleaned_data['monto'])


class SubirEvidencia(AccionOrden):
    accion = 'ver'  # el permiso real se revisa en `permitido`
    form_class = EvidenciaForm
    titulo = 'Agregar evidencia'
    mensaje = 'Evidencia guardada.'

    def permitido(self):
        return puede_evidenciar(self.request.user, self.orden)

    def motivo_bloqueo(self):
        if not self.orden.admite_evidencias:
            return 'La orden ya está entregada o cancelada: no se agregan evidencias.'

    def ayuda(self):
        return 'Foto (JPG, PNG, WEBP) o PDF de hasta 5 MB. Sube cómo llegó el equipo, el trabajo y cómo quedó.'

    def guardar(self, form):
        d = form.cleaned_data
        services.agregar_evidencia(self.orden, d['archivo'], d['tipo'], d['descripcion'], self.request.user)


class RegistrarCierre(AccionOrden):
    accion = 'operar'
    form_class = CierreTecnicoForm
    titulo = 'Cierre técnico'
    mensaje = 'Cierre técnico guardado. Ya se puede finalizar la orden.'

    def motivo_bloqueo(self):
        if self.orden.estado != Estado.EN_PRUEBA:
            return 'El cierre técnico se registra mientras la orden está «En prueba».'

    def kwargs_formulario(self):
        return {'instance': self.orden.cierre}

    def ayuda(self):
        return 'Describe lo que se hizo y cómo salió la prueba final. Es requisito para finalizar la orden.'

    def guardar(self, form):
        d = form.cleaned_data
        services.registrar_cierre(self.orden, self.request.user, d['trabajo_realizado'],
                                  d['resultado_pruebas'], d['pruebas_ok'], d['recomendaciones'])
        if not d['pruebas_ok']:
            self.mensaje = 'Cierre guardado, pero la prueba no fue satisfactoria: no se podrá finalizar.'


class RegistrarEntrega(AccionOrden):
    form_class = EntregaForm
    titulo = 'Entrega del equipo al cliente'
    texto_boton = '📦 Registrar entrega'
    mensaje = 'Equipo entregado. Acta de entrega registrada.'

    def motivo_bloqueo(self):
        if self.orden.estado != Estado.FINALIZADA:
            return 'Solo se entrega una orden finalizada.'

    def ayuda(self):
        o = self.orden
        cobro = 'sin cobro (garantía)' if o.es_garantia else f'a cobrar {o.total_a_cobrar}'
        return f'{o.equipo} · {cobro}. Al guardar, la orden pasa a «Entregada» y ya no se modifica.'

    def guardar(self, form):
        d = form.cleaned_data
        services.registrar_entrega(self.orden, self.request.user, d['recibido_por'],
                                   d['documento_recibe'], d['conforme'], d['observaciones'])


class ActaEntrega(PermisoMixin, DetailView):
    """Acta de entrega lista para imprimir."""

    modulo = 'ordenes'
    queryset = OrdenTrabajo.objects.select_related('equipo__cliente', 'entrega__entregada_por')
    template_name = 'ordenes/acta.html'

    def get_object(self, queryset=None):
        orden = super().get_object(queryset)
        if orden.acta_entrega is None:
            raise Http404('La orden aún no tiene acta de entrega.')
        return orden


class EvidenciaArchivo(PermisoMixin, View):
    """Entrega el archivo solo a usuarios con sesión (los archivos no tienen URL pública)."""

    modulo = 'ordenes'

    def get(self, request, pk, evidencia_pk):
        evidencia = get_object_or_404(Evidencia, pk=evidencia_pk, orden_id=pk)
        try:
            archivo = evidencia.archivo.open('rb')
        except FileNotFoundError:
            raise Http404('El archivo ya no está en el servidor.')
        tipo, _ = mimetypes.guess_type(evidencia.archivo.name)
        return FileResponse(archivo, content_type=tipo or 'application/octet-stream',
                            as_attachment=bool(request.GET.get('descargar')),
                            filename=evidencia.nombre_original)


class AccionDirecta(PermisoMixin, View):
    """Acción de un solo botón (sin formulario): solo POST."""

    modulo = 'ordenes'
    accion = 'ver'          # el permiso real se revisa en `ejecutar`
    permiso = 'gestionar'

    @cached_property
    def orden(self):
        return get_object_or_404(OrdenTrabajo.objects.select_related('equipo'), pk=self.kwargs['pk'])

    def post(self, request, *args, **kwargs):
        if self.permiso == 'operar':
            permitido = puede_operar(request.user, self.orden)
        elif self.permiso == 'evidenciar':
            permitido = puede_evidenciar(request.user, self.orden)
        else:
            permitido = tiene_permiso(request.user, 'ordenes', self.permiso)
        if not permitido:
            return self.handle_no_permission()
        try:
            self.mensaje = self.ejecutar(request)
        except ErrorOrden as error:
            messages.error(request, str(error))
        else:
            messages.success(request, self.mensaje)
        return redirect(self.orden)

    def get(self, request, *args, **kwargs):
        return redirect(self.orden)


class CambiarEstado(AccionDirecta):
    """Botones del ciclo de la orden. El permiso depende del paso."""

    def post(self, request, *args, **kwargs):
        nuevo = request.POST.get('estado', '')
        if nuevo not in Estado.values:
            messages.error(request, 'Estado desconocido.')
            return redirect(self.orden)
        if nuevo == Estado.ENTREGADA:
            return redirect('ordenes:entregar', pk=self.orden.pk)  # la entrega lleva su acta
        self.permiso = 'gestionar' if nuevo in services.SOLO_GESTION else 'operar'
        self.nuevo = nuevo
        return super().post(request, *args, **kwargs)

    def ejecutar(self, request):
        services.cambiar_estado(self.orden, self.nuevo, request.user, request.POST.get('nota', ''))
        return f'La orden pasó a «{Estado(self.nuevo).label}».'


class QuitarTecnico(AccionDirecta):
    def ejecutar(self, request):
        asignacion = get_object_or_404(Asignacion, pk=self.kwargs['asignacion_pk'], orden=self.orden)
        services.quitar_tecnico(asignacion)
        return 'Técnico quitado de la orden.'


class DevolverRepuesto(AccionDirecta):
    permiso = 'operar'

    def ejecutar(self, request):
        consumo = get_object_or_404(ConsumoRepuesto, pk=self.kwargs['consumo_pk'], orden=self.orden)
        services.devolver_repuesto(consumo, request.user)
        return 'Repuesto devuelto al inventario.'


class EliminarEvidencia(AccionDirecta):
    permiso = 'evidenciar'

    def ejecutar(self, request):
        services.eliminar_evidencia(get_object_or_404(Evidencia, pk=self.kwargs['evidencia_pk'],
                                                      orden=self.orden))
        return 'Evidencia eliminada.'


class EliminarManoObra(AccionDirecta):
    permiso = 'operar'

    def ejecutar(self, request):
        services.eliminar_linea(get_object_or_404(ManoObra, pk=self.kwargs['linea_pk'], orden=self.orden))
        return 'Línea de mano de obra eliminada.'


class EliminarCargo(AccionDirecta):
    permiso = 'operar'

    def ejecutar(self, request):
        services.eliminar_linea(get_object_or_404(OtroCargo, pk=self.kwargs['linea_pk'], orden=self.orden))
        return 'Cargo eliminado.'


# ------------------------------------------------------------------ tarifas de mano de obra
class TarifaLista(ListaBase):
    modulo = 'tarifas'
    model = Tarifa
    titulo = 'Tarifas de mano de obra'
    columnas = (('Tarifa', 'nombre'), ('Valor por hora', 'valor_hora'),
                ('Estado', 'activa_texto', 'activa_clase'))
    campos_busqueda = ('nombre',)
    url_detalle = 'ordenes:tarifa_editar'
    url_nuevo = 'ordenes:tarifa_crear'
    texto_nuevo = 'Nueva tarifa'


class TarifaCrear(CrearBase):
    modulo = 'tarifas'
    model = Tarifa
    form_class = TarifaForm
    titulo = 'Nueva tarifa'
    url_cancelar = 'ordenes:tarifa_lista'
    success_message = 'Tarifa registrada. Las horas ya registradas conservan su tarifa anterior.'


class TarifaEditar(EditarBase):
    modulo = 'tarifas'
    model = Tarifa
    form_class = TarifaForm
    titulo = 'Editar tarifa'
    url_cancelar = 'ordenes:tarifa_lista'
    success_message = 'Tarifa actualizada. Las horas ya registradas conservan su tarifa anterior.'


class OrdenPdf(PermisoMixin, View):
    """Orden de trabajo completa en PDF (la misma información que la ficha)."""

    modulo = 'ordenes'

    def get(self, request, pk):
        orden = get_object_or_404(OrdenTrabajo.objects.select_related('equipo__cliente', 'garantia'), pk=pk)
        return pdf.pdf_orden(orden)


class CotizacionPdf(PermisoMixin, View):
    """Cotización en PDF, lista para enviar al cliente."""

    modulo = 'ordenes'

    def get(self, request, pk, cotizacion_pk):
        cotizacion = get_object_or_404(Cotizacion.objects.select_related('orden__equipo__cliente'),
                                       pk=cotizacion_pk, orden_id=pk)
        return pdf.pdf_cotizacion(cotizacion)


class ActaPdf(ActaEntrega):
    """Acta de entrega en PDF (mismo permiso y mismas reglas que la hoja imprimible)."""

    def render_to_response(self, context, **kwargs):
        return pdf.pdf_acta(self.object)
