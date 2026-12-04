"""Rutas del módulo Órdenes de trabajo (prefijo /ordenes/)."""
from django.urls import path

from . import views

app_name = 'ordenes'

urlpatterns = [
    path('', views.OrdenLista.as_view(), name='lista'),
    path('nueva/', views.OrdenCrear.as_view(), name='crear'),
    path('<int:pk>/', views.OrdenDetalle.as_view(), name='detalle'),
    path('<int:pk>/pdf/', views.OrdenPdf.as_view(), name='pdf'),
    path('<int:pk>/cotizaciones/<int:cotizacion_pk>/pdf/', views.CotizacionPdf.as_view(), name='cotizacion_pdf'),
    path('<int:pk>/editar/', views.OrdenEditar.as_view(), name='editar'),
    path('<int:pk>/estado/', views.CambiarEstado.as_view(), name='estado'),
    # técnicos
    path('<int:pk>/tecnicos/asignar/', views.AsignarTecnico.as_view(), name='tecnico_asignar'),
    path('<int:pk>/tecnicos/<int:asignacion_pk>/quitar/', views.QuitarTecnico.as_view(), name='tecnico_quitar'),
    # diagnóstico
    path('<int:pk>/diagnostico/', views.RegistrarDiagnostico.as_view(), name='diagnostico'),
    # cotización y aprobación
    path('<int:pk>/cotizar/', views.CrearCotizacion.as_view(), name='cotizar'),
    path('<int:pk>/cotizaciones/<int:cotizacion_pk>/responder/', views.ResponderCotizacion.as_view(), name='cotizacion_responder'),
    # repuestos
    path('<int:pk>/repuestos/consumir/', views.ConsumirRepuesto.as_view(), name='consumir'),
    path('<int:pk>/repuestos/<int:consumo_pk>/devolver/', views.DevolverRepuesto.as_view(), name='devolver'),
    # costeo
    path('<int:pk>/horas/nueva/', views.RegistrarHoras.as_view(), name='horas'),
    path('<int:pk>/horas/<int:linea_pk>/eliminar/', views.EliminarManoObra.as_view(), name='horas_eliminar'),
    path('<int:pk>/cargos/nuevo/', views.AgregarCargo.as_view(), name='cargo'),
    path('<int:pk>/cargos/<int:linea_pk>/eliminar/', views.EliminarCargo.as_view(), name='cargo_eliminar'),
    path('<int:pk>/evidencias/nueva/', views.SubirEvidencia.as_view(), name='evidencia_nueva'),
    path('<int:pk>/evidencias/<int:evidencia_pk>/archivo/', views.EvidenciaArchivo.as_view(), name='evidencia_archivo'),
    path('<int:pk>/evidencias/<int:evidencia_pk>/eliminar/', views.EliminarEvidencia.as_view(), name='evidencia_eliminar'),
    path('<int:pk>/cierre/', views.RegistrarCierre.as_view(), name='cierre'),
    path('<int:pk>/entrega/', views.RegistrarEntrega.as_view(), name='entregar'),
    path('<int:pk>/entrega/acta/', views.ActaEntrega.as_view(), name='acta'),
    path('<int:pk>/entrega/acta.pdf', views.ActaPdf.as_view(), name='acta_pdf'),
    path('tarifas/', views.TarifaLista.as_view(), name='tarifa_lista'),
    path('tarifas/nueva/', views.TarifaCrear.as_view(), name='tarifa_crear'),
    path('tarifas/<int:pk>/editar/', views.TarifaEditar.as_view(), name='tarifa_editar'),
]
