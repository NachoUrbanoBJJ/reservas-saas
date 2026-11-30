"""Flujos críticos contra la base de datos real (SQLite de tests)."""

import datetime

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.locales.models import Plan, Tenant
from apps.reservas.models import (
    EstadoTurno,
    EventoAuditoria,
    ExcepcionHorario,
    HorarioSemanal,
    Notificacion,
    Profesional,
    Servicio,
    Turno,
)
from apps.reservas.repositorio import RepositorioORM
from apps.reservas.servicios import cancelar, confirmar, reservar
from domain.excepciones import AntelacionInsuficiente, TurnoNoDisponible
from domain.value_objects import SolicitudTurno

FECHA_FUTURA = datetime.date(2026, 12, 15)


def crear_datos(max_turnos=30, minutos_cancelacion=120):
    plan = Plan.objects.create(
        nombre="Plan de prueba",
        precio_mensual="0.00",
        max_profesionales=5,
        max_turnos_mes=max_turnos,
    )
    local = Tenant.objects.create(
        nombre="Estudio Test",
        slug="estudio-test",
        plan=plan,
        email_contacto="hola@test.com",
        minutos_cancelacion=minutos_cancelacion,
    )
    profesional = Profesional.objects.create(tenant=local, nombre="Ana")
    servicio = Servicio.objects.create(
        tenant=local, nombre="Corte", duracion_min=30, precio="1000.00"
    )
    for dia in range(7):
        HorarioSemanal.objects.create(
            tenant=local,
            profesional=profesional,
            dia_semana=dia,
            hora_inicio=datetime.time(9, 0),
            hora_fin=datetime.time(12, 0),
        )
    return local, profesional, servicio


def nueva_solicitud(local, profesional, servicio, fecha=FECHA_FUTURA, hora=None):
    return SolicitudTurno(
        tenant_id=local.id,
        servicio_id=servicio.id,
        profesional_id=profesional.id,
        fecha=fecha,
        hora_inicio=hora or datetime.time(10, 0),
        duracion_min=30,
        cliente_nombre="Cliente",
        cliente_email="cliente@test.com",
    )


def turno_directo(local, profesional, servicio, estado, fecha, hora):
    return Turno.objects.create(
        tenant=local,
        servicio=servicio,
        profesional=profesional,
        cliente_nombre="Cliente",
        cliente_email="cliente@test.com",
        fecha=fecha,
        hora_inicio=hora,
        hora_fin=datetime.time(hora.hour, hora.minute + 30),
        estado=estado,
    )


@pytest.mark.django_db
def test_repositorio_construye_el_contexto_desde_la_base():
    local, profesional, servicio = crear_datos()
    turno_directo(
        local,
        profesional,
        servicio,
        EstadoTurno.CONFIRMADO,
        FECHA_FUTURA,
        datetime.time(10, 0),
    )
    ExcepcionHorario.objects.create(
        tenant=local,
        fecha=FECHA_FUTURA + datetime.timedelta(days=1),
        motivo=ExcepcionHorario.Motivo.FERIADO,
    )

    contexto = RepositorioORM().contexto_disponibilidad(
        nueva_solicitud(local, profesional, servicio)
    )
    assert len(contexto.franjas) == 1
    assert contexto.franjas[0].duracion_min() == 180
    assert contexto.excepciones == ()
    assert len(contexto.turnos_activos) == 1
    assert contexto.max_turnos_mes == 30
    assert contexto.turnos_del_mes == 1

    otro_dia = RepositorioORM().contexto_disponibilidad(
        nueva_solicitud(local, profesional, servicio, FECHA_FUTURA + datetime.timedelta(days=1))
    )
    assert len(otro_dia.excepciones) == 1
    assert otro_dia.excepciones[0].todo_el_dia is True


@pytest.mark.django_db
def test_dos_intentos_sobre_el_mismo_slot_dejan_un_solo_turno():
    local, profesional, servicio = crear_datos()
    solicitud = nueva_solicitud(local, profesional, servicio)

    turno_id = reservar(solicitud)
    with pytest.raises(TurnoNoDisponible):
        reservar(solicitud)

    activos = Turno.objects.exclude(
        estado__in=[EstadoTurno.CANCELADO, EstadoTurno.CANCELADO_TARDE, EstadoTurno.NO_SHOW]
    )
    assert activos.count() == 1
    assert activos.first().id == turno_id


@pytest.mark.django_db
def test_la_restriccion_de_la_base_impide_duplicar_activos_aun_sin_reglas():
    local, profesional, servicio = crear_datos()
    datos = dict(
        tenant=local,
        servicio=servicio,
        profesional=profesional,
        cliente_nombre="Cliente",
        cliente_email="cliente@test.com",
        fecha=FECHA_FUTURA,
        hora_inicio=datetime.time(10, 0),
        hora_fin=datetime.time(10, 30),
    )
    Turno.objects.create(**datos)
    with pytest.raises(IntegrityError), transaction.atomic():
        Turno.objects.create(**datos)


@pytest.mark.django_db
def test_cancelar_fuera_de_plazo_no_cambia_estado_ni_notifica():
    local, profesional, servicio = crear_datos(minutos_cancelacion=120)
    hoy = timezone.localdate()
    turno = turno_directo(
        local,
        profesional,
        servicio,
        EstadoTurno.CONFIRMADO,
        hoy,
        datetime.time(0, 1),
    )

    with pytest.raises(AntelacionInsuficiente):
        cancelar(turno.id)

    turno.refresh_from_db()
    assert turno.estado == EstadoTurno.CONFIRMADO.value
    assert Notificacion.objects.filter(turno=turno).count() == 0
    assert EventoAuditoria.objects.filter(turno=turno).count() == 0


@pytest.mark.django_db
def test_fallo_de_email_no_revierte_la_confirmacion(monkeypatch):
    local, profesional, servicio = crear_datos()
    turno = turno_directo(
        local,
        profesional,
        servicio,
        EstadoTurno.PENDIENTE,
        FECHA_FUTURA,
        datetime.time(10, 0),
    )

    def fallar(*_args, **_kwargs):
        raise RuntimeError("SMTP caído")

    monkeypatch.setattr("apps.reservas.notificadores.send_mail", fallar)
    estado = confirmar(turno.id)

    turno.refresh_from_db()
    assert estado == EstadoTurno.CONFIRMADO
    assert turno.estado == EstadoTurno.CONFIRMADO.value
    notificacion = Notificacion.objects.get(turno=turno)
    assert notificacion.estado == Notificacion.Estado.FALLIDA.value
    assert "SMTP caído" in notificacion.error


@pytest.mark.django_db
def test_cada_cambio_de_estado_deja_evento_de_auditoria():
    local, profesional, servicio = crear_datos()
    turno_id = reservar(nueva_solicitud(local, profesional, servicio))
    confirmar(turno_id)
    cancelar(turno_id)

    eventos = EventoAuditoria.objects.filter(turno_id=turno_id).order_by("creado_at", "id")
    assert [evento.tipo for evento in eventos] == [
        "TURNO_CREADO",
        "ESTADO_CAMBIADO",
        "ESTADO_CAMBIADO",
    ]
    cambios = [evento for evento in eventos if evento.tipo == "ESTADO_CAMBIADO"]
    assert cambios[0].datos["nuevo"] == EstadoTurno.CONFIRMADO.value
    assert cambios[1].datos["anterior"] == EstadoTurno.CONFIRMADO.value
    assert cambios[1].datos["nuevo"] == EstadoTurno.CANCELADO.value
