"""Horarios libres para la ficha pública.

No implementa reglas nuevas: arma solicitudes candidatas y las pasa por el mismo
ValidadorDisponibilidad que usa la reserva real. Así el calendario y el alta
siempre coinciden.
"""

from datetime import time

from apps.reservas.repositorio import RepositorioORM
from apps.reservas.servicios import construir_validador_disponibilidad
from domain.excepciones import DomainError
from domain.value_objects import SolicitudTurno

PASO_MINUTOS = 15


def _hora_desde_minutos(minutos):
    return time(minutos // 60, minutos % 60)


def turnos_disponibles(local_id, servicio_id, profesional_id, fecha, duracion_min):
    """Devuelve las horas libres de un profesional para una fecha.

    Las reglas de horario, feriado, solape y cupo vienen de B4. Este función
    solo enumera candidatos y descarta los que el dominio rechaza.
    """
    validador = construir_validador_disponibilidad()
    repositorio = RepositorioORM()

    base = SolicitudTurno(
        tenant_id=local_id,
        servicio_id=servicio_id,
        profesional_id=profesional_id,
        fecha=fecha,
        hora_inicio=time(0, 0),
        duracion_min=duracion_min,
        cliente_nombre="",
        cliente_email="",
    )
    contexto = repositorio.contexto_disponibilidad(base)
    if not contexto.franjas:
        return []

    libres = []
    for franja in contexto.franjas:
        inicio = franja.inicio.hour * 60 + franja.inicio.minute
        fin = franja.fin.hour * 60 + franja.fin.minute
        for minutos in range(inicio, fin - duracion_min + 1, PASO_MINUTOS):
            candidata = SolicitudTurno(
                tenant_id=local_id,
                servicio_id=servicio_id,
                profesional_id=profesional_id,
                fecha=fecha,
                hora_inicio=_hora_desde_minutos(minutos),
                duracion_min=duracion_min,
                cliente_nombre="",
                cliente_email="",
            )
            try:
                validador.validar(candidata, contexto)
            except DomainError:
                continue
            libres.append(candidata.hora_inicio)
    return libres
