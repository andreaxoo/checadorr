from django.urls import path
from . import views

urlpatterns = [
    path('', views.checador_view, name='inicio'),
    path('departamentos/', views.departamentos_view, name='departamentos'),
    path('horarios/', views.horarios_view, name='horarios'),
    path('empleados/', views.empleados_view, name='empleados'),
    path('incidencias/', views.incidencias_view, name='incidencias'),
    path('checador/', views.checador_view, name='checador'),
    path('checador/marcar/', views.checador_view, name='registrar_checada'),

    # Autenticación
    path('login/', views.login_view, name='login'),
    path('registro/', views.registro_view, name='registro'),
    path('logout/', views.logout_view, name='logout'),
]
