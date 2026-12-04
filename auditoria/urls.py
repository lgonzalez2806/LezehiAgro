from django.urls import path

from . import views

app_name = 'auditoria'

urlpatterns = [
    path('', views.RegistroLista.as_view(), name='lista'),
    path('<int:pk>/', views.RegistroDetalle.as_view(), name='detalle'),
]
