import datetime

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from apps.locales.management.commands.inicializar_planes import PLANES
from apps.locales.models import Plan, Tenant
from apps.reservas.models import EstadoTurno, Profesional, Servicio, Turno
from apps.usuarios.models import Perfil

User = get_user_model()


def crear_local():
    plan = Plan.objects.create(
        nombre="Plan prueba",
        precio_mensual="0.00",
        max_profesionales=1,
        max_turnos_mes=10,
    )
    return Tenant.objects.create(
        nombre="Estudio prueba",
        slug="estudio-prueba",
        plan=plan,
        email_contacto="hola@example.com",
    )


@pytest.mark.django_db
def test_inicializar_planes_crea_gratis_y_pro():
    from django.core.management import call_command

    call_command("inicializar_planes", verbosity=0)
    assert Plan.objects.filter(nombre__in=[p["nombre"] for p in PLANES]).count() == 2


@pytest.mark.django_db
def test_duracion_debe_ser_multiplo_de_quince():
    local = crear_local()
    servicio = Servicio(
        tenant=local,
        nombre="Corte",
        duracion_min=20,
        precio="1000.00",
    )
    with pytest.raises(ValidationError):
        servicio.full_clean()


@pytest.mark.django_db
def test_no_se_pueden_crear_dos_turnos_activos_en_el_mismo_slot():
    local = crear_local()
    profesional = Profesional.objects.create(tenant=local, nombre="Ana")
    servicio = Servicio.objects.create(
        tenant=local, nombre="Corte", duracion_min=30, precio="1000.00"
    )
    datos = dict(
        tenant=local,
        servicio=servicio,
        profesional=profesional,
        cliente_nombre="Cliente",
        cliente_email="cliente@example.com",
        fecha=datetime.date(2026, 12, 15),
        hora_inicio=datetime.time(10, 0),
        hora_fin=datetime.time(10, 30),
    )
    Turno.objects.create(**datos)
    with pytest.raises(IntegrityError), transaction.atomic():
        Turno.objects.create(**datos)


@pytest.mark.django_db
def test_cancelar_libera_el_slot():
    local = crear_local()
    profesional = Profesional.objects.create(tenant=local, nombre="Ana")
    servicio = Servicio.objects.create(
        tenant=local, nombre="Corte", duracion_min=30, precio="1000.00"
    )
    datos = dict(
        tenant=local,
        servicio=servicio,
        profesional=profesional,
        cliente_nombre="Cliente",
        cliente_email="cliente@example.com",
        fecha=datetime.date(2026, 12, 15),
        hora_inicio=datetime.time(10, 0),
        hora_fin=datetime.time(10, 30),
    )
    turno = Turno.objects.create(**datos)
    turno.estado = EstadoTurno.CANCELADO
    turno.save(update_fields=["estado"])
    Turno.objects.create(**datos)
    assert Turno.objects.count() == 2


@pytest.mark.django_db
def test_un_usuario_tiene_un_solo_perfil_por_local():
    local = crear_local()
    user = User.objects.create_user(username="ana", password="clave-segura-123")
    Perfil.objects.create(user=user, tenant=local, rol=Perfil.Rol.DUENO)
    with pytest.raises(IntegrityError), transaction.atomic():
        Perfil.objects.create(user=user, tenant=local, rol=Perfil.Rol.CLIENTE)
