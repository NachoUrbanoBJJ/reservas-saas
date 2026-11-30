"""Objetos de valor inmutables del dominio.

No tienen identidad propia: se comparan por valor y no dependen del ORM.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal


@dataclass(frozen=True)
class RangoHorario:
    inicio: time
    fin: time

    def solapa(self, otro: RangoHorario) -> bool:
        return self.inicio < otro.fin and otro.inicio < self.fin

    def contiene(self, otro: RangoHorario) -> bool:
        return self.inicio <= otro.inicio and otro.fin <= self.fin

    def duracion_min(self) -> int:
        inicio = datetime.combine(date.min, self.inicio)
        fin = datetime.combine(date.min, self.fin)
        return int((fin - inicio).total_seconds() // 60)


@dataclass(frozen=True)
class Dinero:
    monto: Decimal
    moneda: str = "ARS"

    def __add__(self, otro: Dinero) -> Dinero:
        if not isinstance(otro, Dinero):
            return NotImplemented
        if otro.moneda != self.moneda:
            raise ValueError("No se pueden sumar importes de monedas distintas")
        return Dinero(self.monto + otro.monto, self.moneda)

    def __str__(self) -> str:
        return f"{self.monto} {self.moneda}"


@dataclass(frozen=True)
class SolicitudTurno:
    tenant_id: int
    servicio_id: int
    profesional_id: int
    fecha: date
    hora_inicio: time
    duracion_min: int
    cliente_nombre: str
    cliente_email: str
    cliente_telefono: str = ""
    cliente_id: int | None = None

    @property
    def hora_fin(self) -> time:
        inicio = datetime.combine(self.fecha, self.hora_inicio)
        return (inicio + timedelta(minutes=self.duracion_min)).time()

    @property
    def rango(self) -> RangoHorario:
        return RangoHorario(self.hora_inicio, self.hora_fin)


@dataclass(frozen=True)
class ExcepcionHorarioVO:
    fecha: date
    todo_el_dia: bool
    rango: RangoHorario | None = None


@dataclass(frozen=True)
class SlotOcupado:
    fecha: date
    rango: RangoHorario


@dataclass(frozen=True)
class TurnoParaCancelar:
    fecha: date
    hora_inicio: time
    estado: str
    minutos_cancelacion: int
    ahora: datetime


@dataclass(frozen=True)
class ContextoDisponibilidad:
    """Datos que el repositorio entrega a las reglas.

    `franjas` ya viene filtrada para el día de la solicitud.
    """

    franjas: tuple[RangoHorario, ...] = ()
    excepciones: tuple[ExcepcionHorarioVO, ...] = ()
    turnos_activos: tuple[SlotOcupado, ...] = ()
    max_turnos_mes: int = 0
    turnos_del_mes: int = 0


@dataclass(frozen=True)
class Aviso:
    tenant_id: int
    turno_id: int
    tipo: str
    destinatario: str
    asunto: str
    cuerpo: str


@dataclass(frozen=True)
class ResultadoEnvio:
    canal: str
    exitoso: bool
    error: str = ""
