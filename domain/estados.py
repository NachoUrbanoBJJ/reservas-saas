"""Máquina de estados de un turno."""

from enum import Enum

from .excepciones import TransicionInvalida


class EstadoTurno(str, Enum):
    PENDIENTE = "PENDIENTE"
    CONFIRMADO = "CONFIRMADO"
    COMPLETADO = "COMPLETADO"
    CANCELADO = "CANCELADO"
    CANCELADO_TARDE = "CANCELADO_TARDE"
    NO_SHOW = "NO_SHOW"


TRANSICIONES = {
    EstadoTurno.PENDIENTE: {EstadoTurno.CONFIRMADO, EstadoTurno.CANCELADO},
    EstadoTurno.CONFIRMADO: {
        EstadoTurno.COMPLETADO,
        EstadoTurno.CANCELADO,
        EstadoTurno.NO_SHOW,
    },
    EstadoTurno.CANCELADO: set(),
    EstadoTurno.CANCELADO_TARDE: set(),
    EstadoTurno.COMPLETADO: set(),
    EstadoTurno.NO_SHOW: set(),
}


class MaquinaEstadosTurno:
    """Centraliza qué cambios de estado son legítimos."""

    def transicionar(self, actual: EstadoTurno, destino: EstadoTurno) -> EstadoTurno:
        permitidos = TRANSICIONES.get(actual, set())
        if destino not in permitidos:
            raise TransicionInvalida(
                f"No se puede pasar de {actual.value} a {destino.value}"
            )
        return destino

    def estados_posibles(self, actual: EstadoTurno) -> set[EstadoTurno]:
        return set(TRANSICIONES.get(actual, set()))
