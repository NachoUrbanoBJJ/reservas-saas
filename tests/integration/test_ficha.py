"""La ficha pública se alimenta del mismo dominio que la reserva."""

from datetime import time, timedelta

import pytest
from django.utils import timezone

from apps.locales.models import Plan, Tenant
from apps.reservas.models import (
    EstadoTurno,
    HorarioSemanal,
    Profesional,
    Servicio,
    Turno,
)


@pytest.fixture
def local_con_datos(db):
    plan = Plan.objects.create(
        nombre="Plan ficha",
        precio_mensual="0.00",
        max_profesionales=5,
        max_turnos_mes=30,
    )
    local = Tenant.objects.create(
        nombre="Barberia Demo",
        slug="barberia-demo",
        plan=plan,
        email_contacto="hola@barberia.com",
        descripcion="Cortes y afeitados para todo el barrio.",
    )
    profesional = Profesional.objects.create(tenant=local, nombre="Ana")
    servicio = Servicio.objects.create(
        tenant=local,
        nombre="Corte clásico",
        descripcion="Corte con tijera y afeitado.",
        duracion_min=30,
        precio="1500.00",
    )
    for dia in range(7):
        HorarioSemanal.objects.create(
            tenant=local,
            profesional=profesional,
            dia_semana=dia,
            hora_inicio=time(9, 0),
            hora_fin=time(12, 0),
        )
    return local, profesional, servicio


@pytest.mark.django_db
def test_ficha_muestra_datos_y_horarios_libres(client, local_con_datos):
    local, profesional, _servicio = local_con_datos

    response = client.get(f"/{local.slug}/")

    assert response.status_code == 200
    contenido = response.content.decode()
    assert "Barberia Demo" in contenido
    assert "Cortes y afeitados para todo el barrio." in contenido
    assert "Corte clásico" in contenido
    assert "Ana" in contenido
    assert "10:00" in contenido
    assert len(response.context["agenda"]) == 14


@pytest.mark.django_db
def test_turno_ocupado_desaparece_del_calendario(client, local_con_datos):
    local, profesional, servicio = local_con_datos
    fecha = timezone.localdate() + timedelta(days=3)
    Turno.objects.create(
        tenant=local,
        servicio=servicio,
        profesional=profesional,
        cliente_nombre="Cliente ocupado",
        cliente_email="ocupado@test.com",
        fecha=fecha,
        hora_inicio=time(10, 0),
        hora_fin=time(10, 30),
        estado=EstadoTurno.CONFIRMADO,
    )

    response = client.get(f"/{local.slug}/")
    dia = next(item for item in response.context["agenda"] if item["fecha"] == fecha)

    assert time(9, 0) in dia["horas"]
    assert time(10, 0) not in dia["horas"]
    assert time(10, 15) not in dia["horas"]


@pytest.mark.django_db
def test_ficha_inexistente_o_inactiva_da_404(client, local_con_datos):
    local, _profesional, _servicio = local_con_datos

    assert client.get("/no-existe/").status_code == 404

    local.activo = False
    local.save()
    assert client.get(f"/{local.slug}/").status_code == 404


@pytest.mark.django_db
def test_raiz_redirige_al_primer_local_activo(client, local_con_datos):
    local, _profesional, _servicio = local_con_datos

    response = client.get("/")

    assert response.status_code == 302
    assert response.url == f"/{local.slug}/"
