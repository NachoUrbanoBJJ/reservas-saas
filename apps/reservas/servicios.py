"""Punto de entrada de la aplicación a las reglas de negocio.

Las vistas web (B5), los comandos de demostración y, más adelante, la API de
Android (B9) llaman a estas funciones. Acá se abre la transacción: es lo que
hace efectivo el select_for_update del repositorio.
"""

from django.db import transaction
from django.utils import timezone

from apps.reservas.notificadores import NotificadorDjango
from apps.reservas.repositorio import RepositorioORM
from domain.estados import MaquinaEstadosTurno
from domain.reglas import (
    ReglaAntelacionCancelacion,
    ReglaCupoDelPlan,
    ReglaExcepciones,
    ReglaHorarioSemanal,
    ReglaSinSolape,
    ValidadorCancelacion,
    ValidadorDisponibilidad,
)
from domain.servicios import ServicioReservas


def construir_validador_disponibilidad():
    """Las mismas reglas que usa la reserva y usa la ficha pública."""
    return ValidadorDisponibilidad(
        [
            ReglaHorarioSemanal(),
            ReglaExcepciones(),
            ReglaSinSolape(),
            ReglaCupoDelPlan(),
        ]
    )


def construir_servicio_reservas():
    """Ensambla el servicio con sus dependencias, sin globales ocultas."""
    return ServicioReservas(
        validador=construir_validador_disponibilidad(),
        maquina=MaquinaEstadosTurno(),
        notificador=NotificadorDjango(),
        repositorio=RepositorioORM(),
        validador_cancelacion=ValidadorCancelacion([ReglaAntelacionCancelacion()]),
        reloj=timezone.now,
    )


@transaction.atomic
def reservar(solicitud):
    return construir_servicio_reservas().reservar(solicitud)


@transaction.atomic
def confirmar(turno_id, actor="recepcionista"):
    return construir_servicio_reservas().confirmar(turno_id, actor)


@transaction.atomic
def cancelar(turno_id, actor="cliente", motivo="cancelación"):
    return construir_servicio_reservas().cancelar(turno_id, actor, motivo)
