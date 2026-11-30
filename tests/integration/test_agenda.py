"""La agenda respeta el rol del usuario y delega los cambios en B4."""

from datetime import time, timedelta
from types import SimpleNamespace

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.locales.models import Plan, Tenant
from apps.reservas.models import (
    EstadoTurno,
    EventoAuditoria,
    Profesional,
    Servicio,
    Turno,
)
from apps.usuarios.models import Perfil


@pytest.fixture
def agenda_data(db):
    plan = Plan.objects.create(
        nombre="Plan agenda",
        precio_mensual="0.00",
        max_profesionales=5,
        max_turnos_mes=30,
    )
    local = Tenant.objects.create(
        nombre="Estudio Agenda",
        slug="estudio-agenda",
        plan=plan,
        email_contacto="hola@agenda.com",
        minutos_cancelacion=120,
    )
    profesional = Profesional.objects.create(tenant=local, nombre="Ana")
    otro = Profesional.objects.create(tenant=local, nombre="Beto")
    servicio = Servicio.objects.create(
        tenant=local, nombre="Corte", duracion_min=30, precio="1000.00"
    )
    fecha = timezone.localdate() + timedelta(days=3)
    turno = Turno.objects.create(
        tenant=local,
        servicio=servicio,
        profesional=profesional,
        cliente_nombre="Cliente Agenda",
        cliente_email="agenda@test.com",
        fecha=fecha,
        hora_inicio=time(10, 0),
        hora_fin=time(10, 30),
    )
    Usuario = get_user_model()
    recepcion = Usuario.objects.create_user("recepcion", password="recepcion123")
    Perfil.objects.create(
        user=recepcion, tenant=local, rol=Perfil.Rol.RECEPCIONISTA
    )
    cliente = Usuario.objects.create_user("cliente", password="cliente123")
    Perfil.objects.create(user=cliente, tenant=local, rol=Perfil.Rol.CLIENTE)
    return SimpleNamespace(
        local=local,
        profesional=profesional,
        otro=otro,
        fecha=fecha,
        turno=turno,
        recepcion=recepcion,
        cliente=cliente,
    )


def url_agenda(datos):
    return f"/{datos.local.slug}/agenda/?fecha={datos.fecha.isoformat()}"


@pytest.mark.django_db
def test_anónimo_es_enviado_a_login(client, agenda_data):
    respuesta = client.get(url_agenda(agenda_data))

    assert respuesta.status_code == 302
    assert "/accounts/login/" in respuesta.url
    assert "next=" in respuesta.url


@pytest.mark.django_db
def test_cliente_no_puede_ver_la_agenda(client, agenda_data):
    client.force_login(agenda_data.cliente)

    respuesta = client.get(url_agenda(agenda_data))

    assert respuesta.status_code == 403


@pytest.mark.django_db
def test_recepcionista_ve_los_turnos_y_puede_filtrar(client, agenda_data):
    client.force_login(agenda_data.recepcion)

    respuesta = client.get(url_agenda(agenda_data))
    contenido = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert "Cliente Agenda" in contenido
    assert "Confirmar" in contenido

    filtrada = client.get(
        f"/{agenda_data.local.slug}/agenda/?fecha={agenda_data.fecha.isoformat()}"
        f"&profesional={agenda_data.otro.id}"
    )
    assert "Cliente Agenda" not in filtrada.content.decode()


@pytest.mark.django_db
def test_confirmar_desde_la_agenda_pasa_por_la_maquina_de_estados(client, agenda_data):
    client.force_login(agenda_data.recepcion)

    respuesta = client.post(
        url_agenda(agenda_data),
        {"turno_id": agenda_data.turno.id, "accion": "confirmar"},
    )
    agenda_data.turno.refresh_from_db()

    assert respuesta.status_code == 302
    assert agenda_data.turno.estado == EstadoTurno.CONFIRMADO.value
    assert EventoAuditoria.objects.filter(
        turno=agenda_data.turno, tipo="ESTADO_CAMBIADO"
    ).exists()


@pytest.mark.django_db
def test_cancelar_desde_la_agenda(client, agenda_data):
    client.force_login(agenda_data.recepcion)

    respuesta = client.post(
        url_agenda(agenda_data),
        {"turno_id": agenda_data.turno.id, "accion": "cancelar"},
    )
    agenda_data.turno.refresh_from_db()

    assert respuesta.status_code == 302
    assert agenda_data.turno.estado == EstadoTurno.CANCELADO.value


@pytest.mark.django_db
def test_transicion_invalida_muestra_error_y_no_cambia_el_estado(client, agenda_data):
    client.force_login(agenda_data.recepcion)
    agenda_data.turno.estado = EstadoTurno.CANCELADO.value
    agenda_data.turno.save()

    respuesta = client.post(
        url_agenda(agenda_data),
        {"turno_id": agenda_data.turno.id, "accion": "confirmar"},
        follow=True,
    )
    agenda_data.turno.refresh_from_db()

    assert respuesta.status_code == 200
    assert "No se puede pasar" in respuesta.content.decode()
    assert agenda_data.turno.estado == EstadoTurno.CANCELADO.value
