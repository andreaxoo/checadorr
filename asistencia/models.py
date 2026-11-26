from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Departamento(models.Model):
    id_departamento = models.AutoField(primary_key=True)
    nombre_departamento = models.CharField(max_length=100, unique=True, verbose_name="Nombre del Departamento")

    class Meta:
        verbose_name = "Departamento"
        verbose_name_plural = "Departamentos"
        ordering = ['nombre_departamento']

    def __str__(self):
        return self.nombre_departamento


class HorarioTurno(models.Model):
    id_horario = models.AutoField(primary_key=True)
    nombre_turno = models.CharField(max_length=100, verbose_name="Nombre del Turno")
    hora_entrada_oficial = models.TimeField(verbose_name="Hora de Entrada Oficial")
    hora_salida_oficial = models.TimeField(verbose_name="Hora de Salida Oficial")
    tolerancia_minutos = models.PositiveIntegerField(default=10, verbose_name="Tolerancia (minutos)")

    class Meta:
        verbose_name = "Horario / Turno"
        verbose_name_plural = "Horarios y Turnos"
        ordering = ['hora_entrada_oficial']

    def __str__(self):
        entrada = self.hora_entrada_oficial.strftime('%H:%M') if self.hora_entrada_oficial else ''
        salida = self.hora_salida_oficial.strftime('%H:%M') if self.hora_salida_oficial else ''
        return f"{self.nombre_turno} ({entrada} - {salida})"


class Sucursal(models.Model):
    nombre = models.CharField(max_length=100)
    direccion = models.CharField(max_length=255)

    def __str__(self):
        return self.nombre


class Empleado(models.Model):
    # En el diagrama E-R: PK id_empleado
    id = models.BigAutoField(primary_key=True)
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='empleado')
    numero_empleado = models.CharField(max_length=20, unique=True, null=True, blank=True, verbose_name="Número de Empleado")
    nombres = models.CharField(max_length=100, default="", verbose_name="Nombres")
    apellidos = models.CharField(max_length=100, default="", verbose_name="Apellidos")
    curp = models.CharField(max_length=18, unique=True, verbose_name="CURP")
    id_departamento = models.ForeignKey(
        Departamento,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='id_departamento',
        related_name='empleados',
        verbose_name="Departamento"
    )
    id_horario = models.ForeignKey(
        HorarioTurno,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='id_horario',
        related_name='empleados',
        verbose_name="Horario / Turno"
    )
    activo = models.BooleanField(default=True, verbose_name="Activo")

    # Campos existentes para preservar compatibilidad
    nombre = models.CharField(max_length=100, blank=True, default="")
    rfc = models.CharField(max_length=13, blank=True, null=True, help_text="RFC del SAT")
    sucursal = models.ForeignKey(Sucursal, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        verbose_name = "Empleado"
        verbose_name_plural = "Empleados"
        ordering = ['numero_empleado', 'nombres']

    @property
    def id_empleado(self):
        return self.id

    @property
    def nombre_completo(self):
        full = f"{self.nombres} {self.apellidos}".strip()
        return full if full else (self.nombre or "Sin nombre")

    @classmethod
    def generar_numero_empleado(cls):
        max_num = 0
        for val in cls.objects.exclude(numero_empleado__isnull=True).values_list('numero_empleado', flat=True):
            if val and val.startswith('EMP-'):
                sufijo = val[4:]
                if sufijo.isdigit():
                    max_num = max(max_num, int(sufijo))
        siguiente = max_num + 1
        candidato = f"EMP-{siguiente:03d}"
        while cls.objects.filter(numero_empleado=candidato).exists():
            siguiente += 1
            candidato = f"EMP-{siguiente:03d}"
        return candidato

    def save(self, *args, **kwargs):
        if not self.numero_empleado:
            self.numero_empleado = self.generar_numero_empleado()
        if not self.nombre:
            self.nombre = f"{self.nombres} {self.apellidos}".strip()
        super().save(*args, **kwargs)

    def __str__(self):
        num = f"[{self.numero_empleado}] " if self.numero_empleado else ""
        return f"{num}{self.nombre_completo}"


class RegistroAsistencia(models.Model):
    ESTATUS_CHOICES = [
        ('Asistencia', 'Asistencia'),
        ('Retardo', 'Retardo'),
        ('Falta', 'Falta'),
        ('Justificado', 'Justificado'),
    ]

    # En el diagrama E-R: PK id_registro
    id = models.BigAutoField(primary_key=True)
    id_empleado = models.ForeignKey(
        Empleado,
        on_delete=models.CASCADE,
        db_column='id_empleado',
        null=True,
        blank=True,
        related_name='registros_asistencia',
        verbose_name="Empleado"
    )
    fecha = models.DateField(default=timezone.localdate, verbose_name="Fecha")
    hora_entrada_real = models.TimeField(null=True, blank=True, verbose_name="Hora Entrada Real")
    hora_salida_real = models.TimeField(null=True, blank=True, verbose_name="Hora Salida Real (nulo)")
    estatus = models.CharField(max_length=30, default='Asistencia', choices=ESTATUS_CHOICES, verbose_name="Estatus")
    nota = models.TextField(blank=True, null=True, help_text="Ej. Retardo o comentario", verbose_name="Nota")

    # Compatibilidad con datos y vistas anteriores
    empleado = models.ForeignKey(Empleado, on_delete=models.CASCADE, null=True, blank=True, related_name='registros_anteriores')
    tipo = models.CharField(max_length=10, blank=True, default='')
    fecha_hora = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "Registro de Asistencia"
        verbose_name_plural = "Registros de Asistencia"
        ordering = ['-fecha', '-hora_entrada_real']

    @property
    def id_registro(self):
        return self.id

    def __str__(self):
        emp = self.id_empleado or self.empleado
        nombre = emp.nombre_completo if emp else "Sin empleado"
        return f"{nombre} - {self.fecha} ({self.estatus})"


class IncidenciaJustificante(models.Model):
    TIPO_CHOICES = [
        ('Falta Justificada', 'Falta Justificada'),
        ('Retardo Justificado', 'Retardo Justificado'),
        ('Permiso Médico / Incapacidad', 'Permiso Médico / Incapacidad'),
        ('Permiso Personal', 'Permiso Personal'),
        ('Vacaciones', 'Vacaciones'),
        ('Suspensión', 'Suspensión'),
        ('Otro', 'Otro'),
    ]
    ESTATUS_CHOICES = [
        ('Pendiente', 'Pendiente'),
        ('Aprobado', 'Aprobado'),
        ('Rechazado', 'Rechazado'),
    ]

    id_incidencia = models.AutoField(primary_key=True)
    id_empleado = models.ForeignKey(
        Empleado,
        on_delete=models.CASCADE,
        db_column='id_empleado',
        related_name='incidencias',
        verbose_name="Empleado"
    )
    fecha_inicio = models.DateField(verbose_name="Fecha de Inicio")
    fecha_fin = models.DateField(verbose_name="Fecha de Fin")
    tipo_incidencia = models.CharField(max_length=50, choices=TIPO_CHOICES, verbose_name="Tipo de Incidencia")
    estatus_aprobacion = models.CharField(
        max_length=20,
        choices=ESTATUS_CHOICES,
        default='Pendiente',
        verbose_name="Estatus de Aprobación"
    )
    motivo = models.TextField(blank=True, null=True, verbose_name="Motivo / Justificación")

    class Meta:
        verbose_name = "Incidencia / Justificante"
        verbose_name_plural = "Incidencias y Justificantes"
        ordering = ['-fecha_inicio']

    def __str__(self):
        return f"{self.id_empleado.nombre_completo} - {self.tipo_incidencia} ({self.fecha_inicio} a {self.fecha_fin})"
