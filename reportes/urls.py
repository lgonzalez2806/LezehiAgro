from django.urls import path

from . import views

app_name = 'reportes'

urlpatterns = [
    path('', views.Resumen.as_view(), name='resumen'),
    path('resumen.pdf', views.ResumenPdf.as_view(), name='resumen_pdf'),
    path('ordenes.csv', views.OrdenesCsv.as_view(), name='ordenes_csv'),
]
