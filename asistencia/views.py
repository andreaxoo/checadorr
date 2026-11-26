from datetime import datetime, timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    ChecadorRapidoForm,
    ChecadorUsuarioForm,
    DepartamentoForm,
    EmpleadoForm,
    HorarioTurnoForm,
    IncidenciaJustificanteForm,
    LoginForm,
    RegistroAsistenciaForm,
    RegistroUsuarioForm,
)
from .models import Departamento, Empleado, HorarioTurno, IncidenciaJustificante, RegistroAsistencia


def admin_required(view_func):
    """Requiere sesión iniciada y permisos de administrador (is_staff)."""
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(request, 'Solo los administradores pueden acceder a esta sección.')
            return redirect('checador')
        return view_func(request, *args, **kwargs)
    return _wrapped


def _registrar_movimiento_checador(empleado, tipo, nota=''):
    """Registra una entrada o salida con la hora actual del servidor."""
    ahora = timezone.localtime()
    hoy = ahora.date()
    hora_actual = ahora.time().replace(microsecond=0)

    if tipo == 'SALIDA':
        registro_hoy = RegistroAsistencia.objects.filter(
            id_empleado=empleado,
            fecha=hoy,
            hora_salida_real__isnull=True,
        ).order_by('-id').first()

        if registro_hoy:
            registro_hoy.hora_salida_real = hora_actual
            if nota:
                registro_hoy.nota = f"{registro_hoy.nota or ''} | Salida: {nota}".strip(" |")
            registro_hoy.save()
        else:
            RegistroAsistencia.objects.create(
                id_empleado=empleado,
                fecha=hoy,
                hora_salida_real=hora_actual,
                estatus='Asistencia',
                nota=nota or 'Salida registrada sin entrada previa hoy',
            )
        return f'¡SALIDA registrada a las {hora_actual.strftime("%H:%M:%S")} para {empleado.nombre_completo}!'

    estatus = 'Asistencia'
    if empleado.id_horario:
        h_oficial = empleado.id_horario.hora_entrada_oficial
        tolerancia = empleado.id_horario.tolerancia_minutos
        dt_oficial = datetime.combine(hoy, h_oficial)
        dt_limite = dt_oficial + timedelta(minutes=tolerancia)
        dt_actual = datetime.combine(hoy, hora_actual)
        if dt_actual > dt_limite:
            estatus = 'Retardo'

    RegistroAsistencia.objects.create(
        id_empleado=empleado,
        fecha=hoy,
        hora_entrada_real=hora_actual,
        estatus=estatus,
        nota=nota,
    )
    etiqueta = 'PUNTUAL' if estatus == 'Asistencia' else 'CON RETARDO'
    return f'¡ENTRADA registrada a las {hora_actual.strftime("%H:%M:%S")} ({etiqueta}) para {empleado.nombre_completo}!'


# ============================================================================
# AUTENTICACIÓN
# ============================================================================

def login_view(request):
    if request.user.is_authenticated:
        return redirect('checador')

    if request.method == 'POST':
        login_form = LoginForm(request, data=request.POST)
        if login_form.is_valid():
            user = login_form.get_user()
            login(request, user)
            messages.success(request, f'¡Bienvenido, {user.username}!')
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect('checador')
    else:
        login_form = LoginForm(request)

    return render(request, 'asistencia/auth.html', {
        'login_form': login_form,
        'registro_form': RegistroUsuarioForm(),
        'active_tab': 'login',
        'next': request.GET.get('next', ''),
    })


def registro_view(request):
    if request.user.is_authenticated:
        return redirect('checador')

    if request.method == 'POST':
        registro_form = RegistroUsuarioForm(request.POST)
        if registro_form.is_valid():
            user = registro_form.save()
            login(request, user)
            messages.success(
                request,
                f'¡Cuenta creada con éxito! Bienvenido, {user.first_name} (No. {user.empleado.numero_empleado}). Ya puedes registrar tu entrada o salida.',
            )
            return redirect('checador')
    else:
        registro_form = RegistroUsuarioForm()

    return render(request, 'asistencia/auth.html', {
        'login_form': LoginForm(request),
        'registro_form': registro_form,
        'active_tab': 'registro',
        'next': request.GET.get('next', ''),
    })


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'Has cerrado sesión correctamente.')
    return redirect('login')


# ============================================================================
# 1. DEPARTAMENTOS (Solo Admin)
# ============================================================================

@admin_required
def departamentos_view(request):
    if request.method == 'POST':
        form = DepartamentoForm(request.POST)
        if form.is_valid():
            depto = form.save()
            messages.success(request, f'¡Departamento "{depto.nombre_departamento}" creado con éxito!')
            return redirect('departamentos')
    else:
        form = DepartamentoForm()

    departamentos = Departamento.objects.annotate(total_empleados=Count('empleados')).order_by('nombre_departamento')

    return render(request, 'asistencia/departamentos.html', {
        'form': form,
        'departamentos': departamentos,
        'active_nav': 'departamentos',
    })


# ============================================================================
# 2. HORARIOS / TURNOS (Solo Admin)
# ============================================================================

@admin_required
def horarios_view(request):
    if request.method == 'POST':
        form = HorarioTurnoForm(request.POST)
        if form.is_valid():
            horario = form.save()
            messages.success(request, f'¡Turno "{horario.nombre_turno}" registrado con éxito!')
            return redirect('horarios')
    else:
        form = HorarioTurnoForm()

    horarios = HorarioTurno.objects.annotate(total_empleados=Count('empleados')).order_by('hora_entrada_oficial')

    return render(request, 'asistencia/horarios.html', {
        'form': form,
        'horarios': horarios,
        'active_nav': 'horarios',
    })


# ============================================================================
# 3. EMPLEADOS (Solo Admin)
# ============================================================================

@admin_required
def empleados_view(request):
    if request.method == 'POST':
        form = EmpleadoForm(request.POST)
        if form.is_valid():
            emp = form.save()
            messages.success(request, f'¡Empleado "{emp.nombre_completo}" ({emp.numero_empleado}) registrado con éxito en la plantilla!')
            return redirect('empleados')
    else:
        form = EmpleadoForm()

    empleados = Empleado.objects.select_related('id_departamento', 'id_horario').order_by('numero_empleado')

    return render(request, 'asistencia/empleados.html', {
        'form': form,
        'empleados': empleados,
        'active_nav': 'empleados',
    })


# ============================================================================
# 4. INCIDENCIAS / JUSTIFICANTES (Solo Admin)
# ============================================================================

@admin_required
def incidencias_view(request):
    if request.method == 'POST':
        form = IncidenciaJustificanteForm(request.POST)
        if form.is_valid():
            incidencia = form.save()
            messages.success(
                request,
                f'¡Incidencia/Justificante registrada para {incidencia.id_empleado.nombre_completo} con estatus: {incidencia.estatus_aprobacion}!',
            )
            return redirect('incidencias')
    else:
        form = IncidenciaJustificanteForm()

    incidencias = IncidenciaJustificante.objects.select_related('id_empleado', 'id_empleado__id_departamento').order_by('-fecha_inicio', '-id_incidencia')

    return render(request, 'asistencia/incidencias.html', {
        'form': form,
        'incidencias': incidencias,
        'active_nav': 'incidencias',
    })


# ============================================================================
# 5. REGISTRO ASISTENCIA / CHECADOR (Usuario normal + Registro manual Admin)
# ============================================================================

@login_required
def checador_view(request):
    es_admin = request.user.is_staff
    empleado_actual = Empleado.objects.select_related('id_departamento', 'id_horario').filter(user=request.user).first()

    # Sugerir Entrada o Salida según la última checada de hoy del empleado conectado
    tipo_sugerido = 'ENTRADA'
    if empleado_actual:
        hoy = timezone.localdate()
        abierto_hoy = RegistroAsistencia.objects.filter(
            id_empleado=empleado_actual,
            fecha=hoy,
            hora_salida_real__isnull=True,
        ).exists()
        if abierto_hoy:
            tipo_sugerido = 'SALIDA'

    form_usuario = ChecadorUsuarioForm(initial={'tipo': tipo_sugerido})
    form_rapido = ChecadorRapidoForm() if es_admin else None
    form_manual = RegistroAsistenciaForm(initial={'fecha': timezone.localdate()}) if es_admin else None

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'marcar_usuario':
            if not empleado_actual:
                messages.error(request, 'Tu cuenta no tiene un perfil de empleado vinculado. Pide al administrador que te asigne uno.')
                return redirect('checador')
            form_usuario = ChecadorUsuarioForm(request.POST)
            if form_usuario.is_valid():
                msg = _registrar_movimiento_checador(
                    empleado=empleado_actual,
                    tipo=form_usuario.cleaned_data['tipo'],
                    nota=form_usuario.cleaned_data['nota'],
                )
                messages.success(request, msg)
                return redirect('checador')

        elif action == 'marcar_asistencia':
            if not es_admin:
                messages.error(request, 'No tienes permisos para checar por otros empleados.')
                return redirect('checador')
            form_rapido = ChecadorRapidoForm(request.POST)
            if form_rapido.is_valid():
                msg = _registrar_movimiento_checador(
                    empleado=form_rapido.cleaned_data['id_empleado'],
                    tipo=form_rapido.cleaned_data['tipo'],
                    nota=form_rapido.cleaned_data['nota'],
                )
                messages.success(request, msg)
                return redirect('checador')

        elif action == 'registro_manual':
            if not es_admin:
                messages.error(request, 'Solo los administradores pueden hacer registros manuales.')
                return redirect('checador')
            form_manual = RegistroAsistenciaForm(request.POST)
            if form_manual.is_valid():
                reg = form_manual.save()
                messages.success(request, f'¡Registro de asistencia guardado manualmente para {reg.id_empleado.nombre_completo}!')
                return redirect('checador')

    registros_qs = RegistroAsistencia.objects.select_related(
        'id_empleado', 'id_empleado__id_departamento', 'id_empleado__id_horario'
    )
    if not es_admin:
        if empleado_actual:
            registros_qs = registros_qs.filter(id_empleado=empleado_actual)
        else:
            registros_qs = registros_qs.none()

    ultimos_registros = registros_qs.order_by('-fecha', '-hora_entrada_real', '-id')[:15]

    return render(request, 'asistencia/checador.html', {
        'es_admin': es_admin,
        'empleado_actual': empleado_actual,
        'form_usuario': form_usuario,
        'form_rapido': form_rapido,
        'form_manual': form_manual,
        'ultimos_registros': ultimos_registros,
        'hora_actual': timezone.localtime(),
        'active_nav': 'checador',
    })
