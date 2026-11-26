import datetime
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Departamento, Empleado, HorarioTurno, IncidenciaJustificante, RegistroAsistencia


class SistemaChecadorTests(TestCase):
    def setUp(self):
        self.depto = Departamento.objects.create(nombre_departamento='Recursos Humanos')
        self.horario = HorarioTurno.objects.create(
            nombre_turno='Matutino',
            hora_entrada_oficial=datetime.time(8, 0),
            hora_salida_oficial=datetime.time(16, 0),
            tolerancia_minutos=15
        )
        self.admin_user = User.objects.create_superuser(
            username='admin_test',
            email='admin@example.com',
            password='AdminPassword123!'
        )
        self.normal_user = User.objects.create_user(
            username='laura_test',
            password='UserPassword123!'
        )
        self.empleado = Empleado.objects.create(
            user=self.normal_user,
            numero_empleado='EMP-100',
            nombres='Laura Andrea',
            apellidos='Cardoso Olguín',
            curp='CAOL020815MDFRRN01',
            id_departamento=self.depto,
            id_horario=self.horario,
            activo=True
        )

    def test_requiere_login(self):
        for name in ('checador', 'departamentos', 'horarios', 'empleados', 'incidencias'):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse('login'), resp['Location'])

    def test_usuario_normal_solo_checa_entrada_salida_y_no_entra_a_admin(self):
        self.client.force_login(self.normal_user)

        # No puede acceder a módulos de admin
        for name in ('departamentos', 'horarios', 'empleados', 'incidencias'):
            resp = self.client.get(reverse(name))
            self.assertRedirects(resp, reverse('checador'))

        # No puede hacer registro manual
        resp_manual = self.client.post(reverse('checador'), {
            'action': 'registro_manual',
            'id_empleado': self.empleado.pk,
            'fecha': timezone.localdate(),
            'estatus': 'Asistencia',
        })
        self.assertRedirects(resp_manual, reverse('checador'))
        self.assertEqual(RegistroAsistencia.objects.count(), 0)

        # Sí puede marcar Entrada y luego Salida con su propia cuenta
        resp_checador = self.client.get(reverse('checador'))
        self.assertEqual(resp_checador.status_code, 200)
        self.assertContains(resp_checador, 'Laura Andrea Cardoso Olguín')
        self.assertNotContains(resp_checador, 'Registro Manual (Admin)')

        resp_entrada = self.client.post(reverse('checador'), {
            'action': 'marcar_usuario',
            'tipo': 'ENTRADA',
            'nota': 'Llegué puntual',
        })
        self.assertRedirects(resp_entrada, reverse('checador'))

        registro = RegistroAsistencia.objects.get(id_empleado=self.empleado)
        self.assertIsNotNone(registro.hora_entrada_real)
        self.assertIsNone(registro.hora_salida_real)

        resp_salida = self.client.post(reverse('checador'), {
            'action': 'marcar_usuario',
            'tipo': 'SALIDA',
            'nota': 'Fin de turno',
        })
        self.assertRedirects(resp_salida, reverse('checador'))

        registro.refresh_from_db()
        self.assertIsNotNone(registro.hora_salida_real)

    def test_admin_puede_dar_de_alta_todo_y_registro_manual(self):
        self.client.force_login(self.admin_user)

        # Departamento
        resp_depto = self.client.post(reverse('departamentos'), {
            'nombre_departamento': 'Sistemas y TI'
        })
        self.assertRedirects(resp_depto, reverse('departamentos'))
        self.assertTrue(Departamento.objects.filter(nombre_departamento='Sistemas y TI').exists())

        # Horario
        resp_horario = self.client.post(reverse('horarios'), {
            'nombre_turno': 'Vespertino',
            'hora_entrada_oficial': '14:00',
            'hora_salida_oficial': '22:00',
            'tolerancia_minutos': 10
        })
        self.assertRedirects(resp_horario, reverse('horarios'))
        self.assertTrue(HorarioTurno.objects.filter(nombre_turno='Vespertino').exists())

        # Empleado (sin numero_empleado: se asigna automático EMP-101)
        resp_emp = self.client.post(reverse('empleados'), {
            'nombres': 'Jesús Fernando',
            'apellidos': 'Pérez Ahumada',
            'curp': 'PEAJ820128HBCAB899',
            'id_departamento': self.depto.pk,
            'id_horario': self.horario.pk,
            'activo': True
        })
        self.assertRedirects(resp_emp, reverse('empleados'))
        self.assertTrue(Empleado.objects.filter(numero_empleado='EMP-101').exists())

        # Registro de usuario desde /registro/ también asigna número automático (EMP-102)
        self.client.logout()
        resp_reg = self.client.post(reverse('registro'), {
            'username': 'nuevo.usuario',
            'nombres': 'María',
            'apellidos': 'López',
            'curp': 'LOPM950505MDFRRN09',
            'id_departamento': self.depto.pk,
            'id_horario': self.horario.pk,
            'password1': 'ClaveSegura123!',
            'password2': 'ClaveSegura123!',
        })
        self.assertRedirects(resp_reg, reverse('checador'))
        self.assertTrue(Empleado.objects.filter(numero_empleado='EMP-102').exists())
        self.client.force_login(self.admin_user)

        # Incidencia
        hoy = timezone.localdate()
        resp_inc = self.client.post(reverse('incidencias'), {
            'id_empleado': self.empleado.pk,
            'tipo_incidencia': 'Permiso Médico / Incapacidad',
            'fecha_inicio': hoy,
            'fecha_fin': hoy + datetime.timedelta(days=2),
            'estatus_aprobacion': 'Aprobado',
            'motivo': 'Cita médica de rutina'
        })
        self.assertRedirects(resp_inc, reverse('incidencias'))
        self.assertTrue(IncidenciaJustificante.objects.filter(id_empleado=self.empleado).exists())

        # Registro manual en checador
        resp_manual = self.client.post(reverse('checador'), {
            'action': 'registro_manual',
            'id_empleado': self.empleado.pk,
            'fecha': hoy,
            'hora_entrada_real': '08:05',
            'hora_salida_real': '16:00',
            'estatus': 'Asistencia',
            'nota': 'Capturado por admin',
        })
        self.assertRedirects(resp_manual, reverse('checador'))
        self.assertTrue(RegistroAsistencia.objects.filter(id_empleado=self.empleado, nota='Capturado por admin').exists())
