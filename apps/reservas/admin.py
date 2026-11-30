from django.contrib import admin

from .models import (
    EventoAuditoria,
    ExcepcionHorario,
    HorarioSemanal,
    ListaEspera,
    Notificacion,
    Profesional,
    Servicio,
    Turno,
)


@admin.register(Servicio)
class ServicioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tenant", "duracion_min", "precio", "activo", "orden")
    list_filter = ("tenant", "activo")
    search_fields = ("nombre", "tenant__nombre")


@admin.register(Profesional)
class ProfesionalAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tenant", "email", "activo")
    list_filter = ("tenant", "activo")
    search_fields = ("nombre", "email")


@admin.register(HorarioSemanal)
class HorarioSemanalAdmin(admin.ModelAdmin):
    list_display = ("profesional", "dia_semana", "hora_inicio", "hora_fin")
    list_filter = ("profesional__tenant", "dia_semana")


@admin.register(ExcepcionHorario)
class ExcepcionHorarioAdmin(admin.ModelAdmin):
    list_display = ("fecha", "motivo", "profesional", "todo_el_dia")
    list_filter = ("motivo", "profesional__tenant")
    date_hierarchy = "fecha"


@admin.register(Turno)
class TurnoAdmin(admin.ModelAdmin):
    list_display = (
        "fecha",
        "hora_inicio",
        "cliente_nombre",
        "profesional",
        "servicio",
        "estado",
        "tenant",
    )
    list_filter = ("tenant", "estado", "fecha", "profesional")
    search_fields = ("cliente_nombre", "cliente_email", "cliente_telefono")
    date_hierarchy = "fecha"
    readonly_fields = ("creado_at",)


@admin.register(ListaEspera)
class ListaEsperaAdmin(admin.ModelAdmin):
    list_display = ("fecha", "cliente_email", "profesional", "servicio", "notificado_at")
    list_filter = ("tenant", "fecha")


@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ("tipo", "canal", "estado", "turno", "intentos", "enviado_at")
    list_filter = ("tenant", "canal", "tipo", "estado")


@admin.register(EventoAuditoria)
class EventoAuditoriaAdmin(admin.ModelAdmin):
    list_display = ("creado_at", "tipo", "actor", "turno")
    list_filter = ("tenant", "tipo", "actor")
    readonly_fields = ("creado_at",)
