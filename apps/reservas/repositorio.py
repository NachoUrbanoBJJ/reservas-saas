"""Adaptador entre el dominio puro y el ORM de Django.

El dominio define un contrato (RepositorioReservas). Esta clase lo cumple:
traduce objetos de valor a consultas ORM y filas de la base de datos a objetos
de valor. No contiene reglas de negocio.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from django.db import connection
from django.db.models import Q
from django.utils import timezone

from apps.locales.models import Tenant
from apps.reservas.models import (
    ESTADOS_INACTIVOS,
    EstadoTurno,
    EventoAuditoria,
    ExcepcionHorario,
    HorarioSemanal,
    Notificacion,
    Profesional,
    Turno,
)
from domain.excepciones import DomainError
from domain.value_objects import (
    ContextoDisponibilidad,
    ExcepcionHorarioVO,
    RangoHorario,
    SlotOcupado,
    TurnoParaCancelar,
)


class RepositorioORM:
    """Implementación del repositorio usando los modelos de Django."""

    # ---------- Lecturas para las reglas ----------

    def contexto_disponibilidad(self, solicitud):
        """Junta todo lo que las reglas necesitan para evaluar una reserva."""
        profesionales = Profesional.objects.filter(
            pk=solicitud.profesional_id, tenant_id=solicitud.tenant_id
        )
        if connection.in_atomic_block:
            # Dentro de transaction.atomic(), este lock evita que otra reserva
            # use el mismo profesional mientras estamos validando.
            profesionales = profesionales.select_for_update()
        if not profesionales.exists():
            raise DomainError("El profesional no pertenece a ese local")

        franjas = tuple(
            RangoHorario(horario.hora_inicio, horario.hora_fin)
            for horario in HorarioSemanal.objects.filter(
                tenant_id=solicitud.tenant_id,
                profesional_id=solicitud.profesional_id,
                dia_semana=solicitud.fecha.weekday(),
            ).order_by("hora_inicio")
        )

        excepciones = tuple(
            ExcepcionHorarioVO(
                fecha=excepcion.fecha,
                todo_el_dia=excepcion.todo_el_dia,
                rango=(
                    RangoHorario(excepcion.hora_inicio, excepcion.hora_fin)
                    if excepcion.hora_inicio and excepcion.hora_fin
                    else None
                ),
            )
            for excepcion in ExcepcionHorario.objects.filter(
                tenant_id=solicitud.tenant_id, fecha=solicitud.fecha
            ).filter(
                Q(profesional_id=solicitud.profesional_id)
                | Q(profesional__isnull=True)
            )
        )

        turnos_activos = tuple(
            SlotOcupado(turno.fecha, RangoHorario(turno.hora_inicio, turno.hora_fin))
            for turno in Turno.objects.filter(
                tenant_id=solicitud.tenant_id,
                profesional_id=solicitud.profesional_id,
                fecha=solicitud.fecha,
            ).exclude(estado__in=ESTADOS_INACTIVOS)
        )

        local = Tenant.objects.select_related("plan").get(pk=solicitud.tenant_id)
        turnos_del_mes = (
            Turno.objects.filter(
                tenant_id=solicitud.tenant_id,
                fecha__year=solicitud.fecha.year,
                fecha__month=solicitud.fecha.month,
            )
            .exclude(estado__in=ESTADOS_INACTIVOS)
            .count()
        )

        return ContextoDisponibilidad(
            franjas=franjas,
            excepciones=excepciones,
            turnos_activos=turnos_activos,
            max_turnos_mes=local.plan.max_turnos_mes,
            turnos_del_mes=turnos_del_mes,
        )

    # ---------- Escrituras ----------

    def guardar_turno(self, solicitud):
        turno = Turno.objects.create(
            tenant_id=solicitud.tenant_id,
            servicio_id=solicitud.servicio_id,
            profesional_id=solicitud.profesional_id,
            cliente_id=solicitud.cliente_id,
            cliente_nombre=solicitud.cliente_nombre,
            cliente_email=solicitud.cliente_email,
            cliente_telefono=solicitud.cliente_telefono,
            fecha=solicitud.fecha,
            hora_inicio=solicitud.hora_inicio,
            hora_fin=solicitud.hora_fin,
            estado=EstadoTurno.PENDIENTE.value,
        )
        return turno.id

    def cambiar_estado(self, turno_id, estado, actor, motivo, ahora):
        turno = Turno.objects.get(pk=turno_id)
        valor = getattr(estado, "value", estado)
        turno.estado = valor
        campos = ["estado"]

        if valor == EstadoTurno.CONFIRMADO.value:
            turno.confirmado_at = ahora
            campos.append("confirmado_at")
        if valor in (EstadoTurno.CANCELADO.value, EstadoTurno.CANCELADO_TARDE.value):
            turno.cancelado_at = ahora
            campos.append("cancelado_at")

        turno.save(update_fields=campos)

    def registrar_evento(self, turno_id, tipo, actor, datos):
        tenant_id = Turno.objects.values_list("tenant_id", flat=True).get(pk=turno_id)
        EventoAuditoria.objects.create(
            tenant_id=tenant_id,
            turno_id=turno_id,
            tipo=tipo,
            actor=actor,
            datos=datos,
        )

    def registrar_notificacion(self, turno_id, canal, tipo, resultado):
        tenant_id = Turno.objects.values_list("tenant_id", flat=True).get(pk=turno_id)
        exitoso = bool(getattr(resultado, "exitoso", False))
        canal = getattr(resultado, "canal", canal)
        permitidos = {opcion.value for opcion in Notificacion.Canal}
        if canal not in permitidos:
            canal = Notificacion.Canal.EMAIL.value

        Notificacion.objects.create(
            tenant_id=tenant_id,
            turno_id=turno_id,
            canal=canal,
            tipo=tipo,
            estado=(
                Notificacion.Estado.ENVIADA.value
                if exitoso
                else Notificacion.Estado.FALLIDA.value
            ),
            intentos=1,
            error=getattr(resultado, "error", "") or "",
            enviado_at=timezone.now() if exitoso else None,
        )

    # ---------- Lecturas para el servicio ----------

    def obtener_estado(self, turno_id):
        return Turno.objects.values_list("estado", flat=True).get(pk=turno_id)

    def obtener_para_cancelar(self, turno_id):
        turno = Turno.objects.select_related("tenant").get(pk=turno_id)
        zona = ZoneInfo(turno.tenant.zona_horaria)
        ahora_local = datetime.now(zona).replace(tzinfo=None)
        return TurnoParaCancelar(
            fecha=turno.fecha,
            hora_inicio=turno.hora_inicio,
            estado=turno.estado,
            minutos_cancelacion=turno.tenant.minutos_cancelacion,
            ahora=ahora_local,
        )

    def obtener_email_cliente(self, turno_id):
        return Turno.objects.values_list("cliente_email", flat=True).get(pk=turno_id)

    def obtener_tenant_id(self, turno_id):
        return Turno.objects.values_list("tenant_id", flat=True).get(pk=turno_id)
