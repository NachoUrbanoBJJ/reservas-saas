"""Reglas de negocio intercambiables (Strategy + cadena de validación)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Protocol

from .excepciones import (
    AntelacionInsuficiente,
    FueraDeHorario,
    LimiteDelPlan,
    TurnoNoDisponible,
)
from .value_objects import ContextoDisponibilidad, SolicitudTurno, TurnoParaCancelar


class ReglaDisponibilidad(Protocol):
    def validar(
        self, solicitud: SolicitudTurno, contexto: ContextoDisponibilidad
    ) -> None: ...


class ReglaCancelacion(Protocol):
    def validar(self, turno: TurnoParaCancelar) -> None: ...


class ReglaHorarioSemanal:
    def validar(self, solicitud, contexto) -> None:
        if not any(franja.contiene(solicitud.rango) for franja in contexto.franjas):
            raise FueraDeHorario("El turno cae fuera del horario del profesional")


class ReglaExcepciones:
    def validar(self, solicitud, contexto) -> None:
        for excepcion in contexto.excepciones:
            if excepcion.fecha != solicitud.fecha:
                continue
            if excepcion.todo_el_dia:
                raise FueraDeHorario("El local cerró ese día")
            if excepcion.rango and excepcion.rango.solapa(solicitud.rango):
                raise FueraDeHorario("El turno coincide con una excepción de horario")


class ReglaSinSolape:
    def validar(self, solicitud, contexto) -> None:
        for slot in contexto.turnos_activos:
            if slot.fecha == solicitud.fecha and slot.rango.solapa(solicitud.rango):
                raise TurnoNoDisponible("Ese horario ya está reservado")


class ReglaCupoDelPlan:
    def validar(self, solicitud, contexto) -> None:
        if contexto.max_turnos_mes and contexto.turnos_del_mes >= contexto.max_turnos_mes:
            raise LimiteDelPlan("El local agotó los turnos de su plan")


class ReglaAntelacionCancelacion:
    def validar(self, turno: TurnoParaCancelar) -> None:
        inicio = datetime.combine(turno.fecha, turno.hora_inicio)
        limite = inicio - timedelta(minutes=turno.minutos_cancelacion)
        if turno.ahora >= limite:
            raise AntelacionInsuficiente("Ya no se puede cancelar con este plazo")


class ValidadorDisponibilidad:
    def __init__(self, reglas: list[ReglaDisponibilidad]):
        self.reglas = tuple(reglas)

    def validar(self, solicitud, contexto) -> None:
        for regla in self.reglas:
            regla.validar(solicitud, contexto)


class ValidadorCancelacion:
    def __init__(self, reglas: list[ReglaCancelacion]):
        self.reglas = tuple(reglas)

    def validar(self, turno: TurnoParaCancelar) -> None:
        for regla in self.reglas:
            regla.validar(turno)
