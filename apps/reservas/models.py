from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q

from .validators import validar_multiplo_de_15


class EstadoTurno(models.TextChoices):
    PENDIENTE = "PENDIENTE", "Pendiente"
    CONFIRMADO = "CONFIRMADO", "Confirmado"
    COMPLETADO = "COMPLETADO", "Completado"
    CANCELADO = "CANCELADO", "Cancelado"
    CANCELADO_TARDE = "CANCELADO_TARDE", "Cancelado tarde"
    NO_SHOW = "NO_SHOW", "No show"


ESTADOS_INACTIVOS = [
    EstadoTurno.CANCELADO,
    EstadoTurno.CANCELADO_TARDE,
    EstadoTurno.NO_SHOW,
]


class Servicio(models.Model):
    tenant = models.ForeignKey(
        "locales.Tenant", on_delete=models.PROTECT, related_name="servicios"
    )
    nombre = models.CharField(max_length=80)
    descripcion = models.TextField(blank=True)
    duracion_min = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(15),
            MaxValueValidator(480),
            validar_multiplo_de_15,
        ]
    )
    precio = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )
    activo = models.BooleanField(default=True)
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "servicio"
        verbose_name_plural = "servicios"
        ordering = ["orden", "nombre"]
        indexes = [models.Index(fields=["tenant", "activo", "orden"])]

    def __str__(self):
        return f"{self.nombre} ({self.duracion_min} min)"


class Profesional(models.Model):
    tenant = models.ForeignKey(
        "locales.Tenant", on_delete=models.PROTECT, related_name="profesionales"
    )
    nombre = models.CharField(max_length=100)
    email = models.EmailField(blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="profesionales",
    )
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "profesional"
        verbose_name_plural = "profesionales"
        ordering = ["nombre"]
        indexes = [models.Index(fields=["tenant", "activo"])]

    def __str__(self):
        return self.nombre


class HorarioSemanal(models.Model):
    DIAS = (
        (0, "Lunes"),
        (1, "Martes"),
        (2, "Miércoles"),
        (3, "Jueves"),
        (4, "Viernes"),
        (5, "Sábado"),
        (6, "Domingo"),
    )

    tenant = models.ForeignKey(
        "locales.Tenant", on_delete=models.PROTECT, related_name="horarios"
    )
    profesional = models.ForeignKey(
        Profesional, on_delete=models.CASCADE, related_name="horarios"
    )
    dia_semana = models.PositiveSmallIntegerField(choices=DIAS)
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()

    class Meta:
        verbose_name = "horario semanal"
        verbose_name_plural = "horarios semanales"
        ordering = ["profesional", "dia_semana", "hora_inicio"]
        constraints = [
            models.UniqueConstraint(
                fields=["profesional", "dia_semana", "hora_inicio"],
                name="horario_unico_por_franja",
            ),
            models.CheckConstraint(
                condition=Q(hora_fin__gt=F("hora_inicio")),
                name="horario_fin_mayor_que_inicio",
            ),
        ]

    def __str__(self):
        return f"{self.profesional} · {self.get_dia_semana_display()} {self.hora_inicio}-{self.hora_fin}"


class ExcepcionHorario(models.Model):
    class Motivo(models.TextChoices):
        FERIADO = "FERIADO", "Feriado"
        VACACIONES = "VACACIONES", "Vacaciones"
        OTRO = "OTRO", "Otro"

    tenant = models.ForeignKey(
        "locales.Tenant", on_delete=models.PROTECT, related_name="excepciones"
    )
    profesional = models.ForeignKey(
        Profesional,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="excepciones",
        help_text="Vacío aplica a todo el local",
    )
    fecha = models.DateField()
    motivo = models.CharField(max_length=40, choices=Motivo.choices)
    todo_el_dia = models.BooleanField(default=True)
    hora_inicio = models.TimeField(null=True, blank=True)
    hora_fin = models.TimeField(null=True, blank=True)

    class Meta:
        verbose_name = "excepción de horario"
        verbose_name_plural = "excepciones de horario"
        ordering = ["-fecha"]
        indexes = [models.Index(fields=["tenant", "fecha"])]

    def __str__(self):
        quien = self.profesional or "todo el local"
        return f"{self.fecha} · {quien} · {self.get_motivo_display()}"


class Turno(models.Model):
    tenant = models.ForeignKey(
        "locales.Tenant", on_delete=models.PROTECT, related_name="turnos"
    )
    servicio = models.ForeignKey(
        Servicio, on_delete=models.PROTECT, related_name="turnos"
    )
    profesional = models.ForeignKey(
        Profesional, on_delete=models.PROTECT, related_name="turnos"
    )
    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="turnos_como_cliente",
    )
    cliente_nombre = models.CharField(max_length=100)
    cliente_email = models.EmailField()
    cliente_telefono = models.CharField(max_length=30, blank=True)
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    estado = models.CharField(
        max_length=20, choices=EstadoTurno.choices, default=EstadoTurno.PENDIENTE
    )
    notas = models.TextField(blank=True)
    creado_at = models.DateTimeField(auto_now_add=True)
    confirmado_at = models.DateTimeField(null=True, blank=True)
    cancelado_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "turno"
        verbose_name_plural = "turnos"
        ordering = ["-fecha", "hora_inicio"]
        constraints = [
            models.UniqueConstraint(
                fields=["profesional", "fecha", "hora_inicio"],
                condition=~Q(estado__in=ESTADOS_INACTIVOS),
                name="turno_unico_activo_por_slot",
            )
        ]
        indexes = [
            models.Index(fields=["tenant", "fecha", "estado"]),
            models.Index(fields=["profesional", "fecha"]),
        ]

    def __str__(self):
        return f"{self.fecha} {self.hora_inicio} · {self.cliente_nombre} con {self.profesional}"


class ListaEspera(models.Model):
    tenant = models.ForeignKey(
        "locales.Tenant", on_delete=models.PROTECT, related_name="lista_espera"
    )
    servicio = models.ForeignKey(Servicio, on_delete=models.PROTECT)
    profesional = models.ForeignKey(Profesional, on_delete=models.PROTECT)
    fecha = models.DateField()
    cliente_email = models.EmailField()
    notificado_at = models.DateTimeField(null=True, blank=True)
    creado_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "entrada en lista de espera"
        verbose_name_plural = "lista de espera"
        ordering = ["fecha", "creado_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["cliente_email", "profesional", "fecha"],
                name="espera_unica_por_cliente_y_slot",
            )
        ]
        indexes = [models.Index(fields=["tenant", "fecha"])]

    def __str__(self):
        return f"{self.cliente_email} · {self.fecha} con {self.profesional}"


class Notificacion(models.Model):
    class Canal(models.TextChoices):
        EMAIL = "EMAIL", "Email"
        CONSOLA = "CONSOLA", "Consola"
        WHATSAPP = "WHATSAPP", "WhatsApp"

    class Tipo(models.TextChoices):
        CONFIRMACION = "CONFIRMACION", "Confirmación"
        CANCELACION = "CANCELACION", "Cancelación"
        RECORDATORIO = "RECORDATORIO", "Recordatorio"

    class Estado(models.TextChoices):
        ENVIADA = "ENVIADA", "Enviada"
        FALLIDA = "FALLIDA", "Fallida"

    tenant = models.ForeignKey(
        "locales.Tenant", on_delete=models.PROTECT, related_name="notificaciones"
    )
    turno = models.ForeignKey(Turno, on_delete=models.PROTECT, related_name="notificaciones")
    canal = models.CharField(max_length=20, choices=Canal.choices)
    tipo = models.CharField(max_length=30, choices=Tipo.choices)
    estado = models.CharField(max_length=15, choices=Estado.choices)
    intentos = models.PositiveSmallIntegerField(default=0)
    error = models.TextField(blank=True)
    enviado_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "notificación"
        verbose_name_plural = "notificaciones"
        ordering = ["-enviado_at", "-id"]

    def __str__(self):
        return f"{self.get_tipo_display()} por {self.get_canal_display()} · {self.get_estado_display()}"


class EventoAuditoria(models.Model):
    tenant = models.ForeignKey(
        "locales.Tenant", on_delete=models.PROTECT, related_name="eventos"
    )
    turno = models.ForeignKey(
        Turno, on_delete=models.SET_NULL, null=True, blank=True, related_name="eventos"
    )
    tipo = models.CharField(max_length=40)
    actor = models.CharField(max_length=40)
    datos = models.JSONField(default=dict, blank=True)
    creado_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "evento de auditoría"
        verbose_name_plural = "eventos de auditoría"
        ordering = ["-creado_at"]
        indexes = [models.Index(fields=["tenant", "creado_at"])]

    def __str__(self):
        return f"{self.tipo} por {self.actor} · {self.creado_at:%d/%m/%Y %H:%M}"
