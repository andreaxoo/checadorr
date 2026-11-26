from django.contrib import admin
from .models import Departamento, Empleado, HorarioTurno, IncidenciaJustificante, RegistroAsistencia, Sucursal


@admin.register(Departamento)
class DepartamentoAdmin(admin.ModelAdmin):
    list_display = ('id_departamento', 'nombre_departamento')
    search_fields = ('nombre_departamento',)


@admin.register(HorarioTurno)
class HorarioTurnoAdmin(admin.ModelAdmin):
    list_display = ('id_horario', 'nombre_turno', 'hora_entrada_oficial', 'hora_salida_oficial', 'tolerancia_minutos')
    search_fields = ('nombre_turno',)
    list_filter = ('nombre_turno',)


@admin.register(Empleado)
class EmpleadoAdmin(admin.ModelAdmin):
    list_display = ('numero_empleado', 'nombres', 'apellidos', 'curp', 'id_departamento', 'id_horario', 'activo')
    search_fields = ('numero_empleado', 'nombres', 'apellidos', 'curp')
    list_filter = ('id_departamento', 'id_horario', 'activo')


@admin.register(IncidenciaJustificante)
class IncidenciaJustificanteAdmin(admin.ModelAdmin):
    list_display = ('id_incidencia', 'id_empleado', 'tipo_incidencia', 'fecha_inicio', 'fecha_fin', 'estatus_aprobacion')
    list_filter = ('tipo_incidencia', 'estatus_aprobacion', 'fecha_inicio')
    search_fields = ('id_empleado__nombres', 'id_empleado__apellidos', 'id_empleado__numero_empleado', 'motivo')


@admin.register(RegistroAsistencia)
class RegistroAsistenciaAdmin(admin.ModelAdmin):
    list_display = ('id_registro', 'id_empleado', 'fecha', 'hora_entrada_real', 'hora_salida_real', 'estatus')
    list_filter = ('estatus', 'fecha')
    search_fields = ('id_empleado__nombres', 'id_empleado__apellidos', 'id_empleado__numero_empleado', 'nota')
