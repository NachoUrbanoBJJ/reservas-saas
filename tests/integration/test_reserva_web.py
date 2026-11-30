"""La reserva hecha en la web pasa por el mismo servicio que los comandos."""

from datetime import time, timedelta

import pytest
from django.utils import timezone

from apps.locales.models import Plan, Tenant
from apps.reservas.models import (
    EstadoTurno,
    EventoAuditoria,
    HorarioSemanal,
    Notificacion,
    Profesional,
    Servicio,
    Turno,
)


@pytest.fixture
def local_con_datos(db):
    plan = Plan.objects.create(
        nombre="Plan web",
        precio_mensual="0.00",
        max_profesionales=5,
        max_turnos_mes=30,
    )
    local = Tenant.objects.create(
        nombre="Estudio Web",
        slug="estudio-web",
        plan=plan,
        email_contacto="hola@estudioweb.com",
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
            hora_inicio=time(9, 0),
            hora_fin=time(12, 0),
        )
    return local, profesional, servicio


def datos_post(servicio, profesional, fecha, hora="10:00"):
    return {
        "servicio": servicio.id,
        "profesional": profesional.id,
        "fecha": fecha.isoformat(),
        "hora": hora,
        "cliente_nombre": "Cliente Web",
        "cliente_email": "web@test.com",
        "cliente_telefono": "123456",
    }


@pytest.mark.django_db
def test_reserva_desde_la_ficha_crea_turno_y_muestra_comprobante(
    client, local_con_datos
):
    local, profesional, servicio = local_con_datos
    fecha = timezone.localdate() + timedelta(days=3)

    response = client.post(f"/{local.slug}/", datos_post(servicio, profesional, fecha))
    turno = Turno.objects.get(cliente_email="web@test.com")

    assert response.status_code == 302
    assert response.url == f"/{local.slug}/turno/{turno.id}/"
    assert turno.estado == EstadoTurno.PENDIENTE
    assert turno.hora_inicio == time(10, 0)
    assert turno.hora_fin == time(10, 30)
    assert EventoAuditoria.objects.filter(turno=turno, tipo="TURNO_CREADO").exists()
    assert Notificacion.objects.filter(
        turno=turno, estado=Notificacion.Estado.ENVIADA.value
    ).exists()

    comprobante = client.get(response.url)
    assert comprobante.status_code == 200
    assert "Pendiente" in comprobante.content.decode()
    assert "Corte" in comprobante.content.decode()


@pytest.mark.django_db
def test_hora_ocupada_vuelve_al_formulario_con_error(client, local_con_datos):
    local, profesional, servicio = local_con_datos
    fecha = timezone.localdate() + timedelta(days=3)
    Turno.objects.create(
        tenant=local,
        servicio=servicio,
        profesional=profesional,
        cliente_nombre="Otro cliente",
        cliente_email="ocupado@test.com",
        fecha=fecha,
        hora_inicio=time(10, 0),
        hora_fin=time(10, 30),
        estado=EstadoTurno.CONFIRMADO,
    )

    response = client.post(f"/{local.slug}/", datos_post(servicio, profesional, fecha))

    assert response.status_code == 200
    assert "hora" in response.context["form"].errors
    assert not Turno.objects.filter(cliente_email="web@test.com").exists()


@pytest.mark.django_db
def test_no_se_pueden_usar_servicio_ni_profesional_de_otro_local(
    client, local_con_datos
):
    local, profesional, servicio = local_con_datos
    plan = Plan.objects.get(nombre="Plan web")
    otro = Tenant.objects.create(
        nombre="Otro Local", slug="otro-local", plan=plan, email_contacto="otro@test.com"
    )
    otro_servicio = Servicio.objects.create(
        tenant=otro, nombre="Otro corte", duracion_min=30, precio="1000.00"
    )
    otro_profesional = Profesional.objects.create(tenant=otro, nombre="Otra")
    fecha = timezone.localdate() + timedelta(days=3)

    response = client.post(
        f"/{local.slug}/", datos_post(otro_servicio, otro_profesional, fecha)
    )

    assert response.status_code == 200
    assert "servicio" in response.context["form"].errors
    assert "profesional" in response.context["form"].errors
    assert not Turno.objects.filter(cliente_email="web@test.com").exists()


@pytest.mark.django_db
def test_comprobante_de_otro_local_da_404(client, local_con_datos):
    local, profesional, servicio = local_con_datos
    plan = Plan.objects.get(nombre="Plan web")
    otro = Tenant.objects.create(
        nombre="Otro Local", slug="otro-local", plan=plan, email_contacto="otro@test.com"
    )
    turno_ajeno = Turno.objects.create(
        tenant=otro,
        servicio=servicio,
        profesional=profesional,
        cliente_nombre="Ajeno",
        cliente_email="ajeno@test.com",
        fecha=timezone.localdate() + timedelta(days=3),
        hora_inicio=time(11, 0),
        hora_fin=time(11, 30),
    )

    respuesta = client.get(f"/{local.slug}/turno/{turno_ajeno.id}/")

    assert respuesta.status_code == 404
