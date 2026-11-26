from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from .models import Departamento, Empleado, HorarioTurno, IncidenciaJustificante, RegistroAsistencia


class LoginForm(AuthenticationForm):
    error_messages = {
        'invalid_login': 'Usuario o contraseña incorrectos. Verifica tus datos e intenta de nuevo.',
        'inactive': 'Esta cuenta está inactiva.',
    }

    username = forms.CharField(
        label='Usuario',
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Ej. juan.perez',
            'autocomplete': 'username',
        }),
    )
    password = forms.CharField(
        label='Contraseña',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Ingresa tu contraseña',
            'autocomplete': 'current-password',
        }),
    )


class DepartamentoForm(forms.ModelForm):
    class Meta:
        model = Departamento
        fields = ['nombre_departamento']
        widgets = {
            'nombre_departamento': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'Ej. Recursos Humanos, Sistemas, Operaciones...',
                'required': True,
            }),
        }
        labels = {
            'nombre_departamento': 'Nombre del Departamento',
        }


class HorarioTurnoForm(forms.ModelForm):
    class Meta:
        model = HorarioTurno
        fields = ['nombre_turno', 'hora_entrada_oficial', 'hora_salida_oficial', 'tolerancia_minutos']
        widgets = {
            'nombre_turno': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej. Matutino, Vespertino, Nocturno, Mixto',
                'required': True,
            }),
            'hora_entrada_oficial': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time',
                'required': True,
            }),
            'hora_salida_oficial': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time',
                'required': True,
            }),
            'tolerancia_minutos': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'placeholder': 'Ej. 10',
                'required': True,
            }),
        }
        labels = {
            'nombre_turno': 'Nombre del Turno',
            'hora_entrada_oficial': 'Hora de Entrada Oficial',
            'hora_salida_oficial': 'Hora de Salida Oficial',
            'tolerancia_minutos': 'Tolerancia en Minutos',
        }


class EmpleadoForm(forms.ModelForm):
    class Meta:
        model = Empleado
        fields = ['nombres', 'apellidos', 'curp', 'id_departamento', 'id_horario', 'activo']
        widgets = {
            'nombres': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej. Juan Carlos',
                'required': True,
            }),
            'apellidos': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej. García López',
                'required': True,
            }),
            'curp': forms.TextInput(attrs={
                'class': 'form-control text-uppercase',
                'placeholder': 'Ej. GALO800101HDFRRS09',
                'maxlength': 18,
                'required': True,
            }),
            'id_departamento': forms.Select(attrs={
                'class': 'form-select',
            }),
            'id_horario': forms.Select(attrs={
                'class': 'form-select',
            }),
            'activo': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }
        labels = {
            'nombres': 'Nombres',
            'apellidos': 'Apellidos',
            'curp': 'CURP',
            'id_departamento': 'Departamento',
            'id_horario': 'Horario / Turno',
            'activo': 'Empleado Activo',
        }

    def clean_curp(self):
        curp = self.cleaned_data['curp'].strip().upper()
        if len(curp) != 18:
            raise forms.ValidationError('La CURP debe tener exactamente 18 caracteres.')
        qs = Empleado.objects.filter(curp=curp)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('Ya existe un empleado con esa CURP.')
        return curp

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.nombre = f"{instance.nombres} {instance.apellidos}".strip()
        if commit:
            instance.save()
        return instance


class IncidenciaJustificanteForm(forms.ModelForm):
    class Meta:
        model = IncidenciaJustificante
        fields = ['id_empleado', 'tipo_incidencia', 'fecha_inicio', 'fecha_fin', 'estatus_aprobacion', 'motivo']
        widgets = {
            'id_empleado': forms.Select(attrs={
                'class': 'form-select form-select-lg',
                'required': True,
            }),
            'tipo_incidencia': forms.Select(attrs={
                'class': 'form-select',
                'required': True,
            }),
            'fecha_inicio': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
                'required': True,
            }),
            'fecha_fin': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
                'required': True,
            }),
            'estatus_aprobacion': forms.Select(attrs={
                'class': 'form-select',
            }),
            'motivo': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Detalles o justificación (ej. Consulta médica IMSS, permiso con goce de sueldo, etc.)...',
            }),
        }
        labels = {
            'id_empleado': 'Empleado',
            'tipo_incidencia': 'Tipo de Incidencia',
            'fecha_inicio': 'Fecha de Inicio',
            'fecha_fin': 'Fecha de Fin',
            'estatus_aprobacion': 'Estatus de Aprobación',
            'motivo': 'Motivo / Justificación',
        }

    def clean(self):
        cleaned_data = super().clean()
        f_inicio = cleaned_data.get('fecha_inicio')
        f_fin = cleaned_data.get('fecha_fin')
        if f_inicio and f_fin and f_fin < f_inicio:
            raise forms.ValidationError('La fecha de fin no puede ser anterior a la fecha de inicio.')
        return cleaned_data


class RegistroAsistenciaForm(forms.ModelForm):
    class Meta:
        model = RegistroAsistencia
        fields = ['id_empleado', 'fecha', 'hora_entrada_real', 'hora_salida_real', 'estatus', 'nota']
        widgets = {
            'id_empleado': forms.Select(attrs={
                'class': 'form-select',
                'required': True,
            }),
            'fecha': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
                'required': True,
            }),
            'hora_entrada_real': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time',
            }),
            'hora_salida_real': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time',
            }),
            'estatus': forms.Select(attrs={
                'class': 'form-select',
            }),
            'nota': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Observaciones o nota de la checada...',
            }),
        }
        labels = {
            'id_empleado': 'Empleado',
            'fecha': 'Fecha',
            'hora_entrada_real': 'Hora Entrada Real',
            'hora_salida_real': 'Hora Salida Real (nulo)',
            'estatus': 'Estatus',
            'nota': 'Nota',
        }


class ChecadorUsuarioForm(forms.Form):
    """Formulario para que el empleado autenticado elija solo Entrada o Salida."""
    TIPO_CHOICES = [
        ('ENTRADA', 'Entrada'),
        ('SALIDA', 'Salida'),
    ]
    tipo = forms.ChoiceField(
        choices=TIPO_CHOICES,
        label='¿Qué deseas registrar?',
        widget=forms.Select(attrs={'class': 'form-select form-select-lg', 'required': True}),
    )
    nota = forms.CharField(
        label='Nota (opcional)',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. Retardo por transporte, salida a comisión...'}),
    )


class ChecadorRapidoForm(forms.Form):
    """Formulario rápido para que un administrador marque Entrada o Salida a cualquier empleado."""
    TIPO_CHOICES = [
        ('ENTRADA', 'Entrada'),
        ('SALIDA', 'Salida'),
    ]
    id_empleado = forms.ModelChoiceField(
        queryset=Empleado.objects.filter(activo=True),
        label='Selecciona al Empleado',
        empty_label='-- Selecciona un empleado --',
        widget=forms.Select(attrs={'class': 'form-select form-select-lg', 'required': True}),
    )
    tipo = forms.ChoiceField(
        choices=TIPO_CHOICES,
        label='Tipo de movimiento',
        widget=forms.Select(attrs={'class': 'form-select form-select-lg', 'required': True}),
    )
    nota = forms.CharField(
        label='Nota (opcional)',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. Retardo por transporte, salida a comisión...'}),
    )


class RegistroUsuarioForm(UserCreationForm):
    nombres = forms.CharField(
        label='Nombres',
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. Juan Carlos'}),
    )
    apellidos = forms.CharField(
        label='Apellidos',
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. García López'}),
    )
    curp = forms.CharField(
        label='CURP',
        max_length=18,
        widget=forms.TextInput(attrs={'class': 'form-control text-uppercase', 'placeholder': '18 caracteres', 'maxlength': '18'}),
    )
    id_departamento = forms.ModelChoiceField(
        label='Departamento',
        queryset=Departamento.objects.all(),
        required=False,
        empty_label='Selecciona departamento (opcional)',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    id_horario = forms.ModelChoiceField(
        label='Horario / Turno',
        queryset=HorarioTurno.objects.all(),
        required=False,
        empty_label='Selecciona horario (opcional)',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = User
        fields = ('username', 'nombres', 'apellidos', 'curp', 'id_departamento', 'id_horario', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Nombre de usuario'
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Ej. juanca.p',
            'autocomplete': 'username',
        })
        self.fields['password1'].label = 'Contraseña'
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Mínimo 8 caracteres',
            'autocomplete': 'new-password',
        })
        self.fields['password2'].label = 'Confirmar contraseña'
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Repite tu contraseña',
            'autocomplete': 'new-password',
        })

    def clean_curp(self):
        curp = self.cleaned_data['curp'].strip().upper()
        if len(curp) != 18:
            raise forms.ValidationError('La CURP debe tener exactamente 18 caracteres.')
        if Empleado.objects.filter(curp=curp).exists():
            raise forms.ValidationError('Ya existe un empleado con esa CURP.')
        return curp

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        nombres = self.cleaned_data['nombres'].strip()
        apellidos = self.cleaned_data['apellidos'].strip()
        user.first_name = nombres[:150]
        user.last_name = apellidos[:150]
        if commit:
            user.save()
            Empleado.objects.create(
                user=user,
                nombres=nombres,
                apellidos=apellidos,
                nombre=f"{nombres} {apellidos}".strip(),
                curp=self.cleaned_data['curp'],
                id_departamento=self.cleaned_data.get('id_departamento'),
                id_horario=self.cleaned_data.get('id_horario'),
                activo=True,
            )
        return user
