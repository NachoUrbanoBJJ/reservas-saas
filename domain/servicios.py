"""Orquestación de los flujos de reservas.

Las vistas de Django y, en el futuro, la API de Android llaman a estos
servicios. La persistencia se inyecta como repositorio: el dominio no conoce
el ORM.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from .estados import EstadoTurno, MaquinaEstadosTurno
from .notificadores import Notificador
from .reglas import ValidadorCancelacion, ValidadorDisponibilidad
from .value_objects import (
    Aviso,
    ContextoDisponibilidad,
    SolicitudTurno,
    TurnoParaCancelar,
)


class RepositorioReservas(Protocol):
    def contexto_disponibilidad(
        self, solicitud: SolicitudTurno
    ) -> ContextoDisponibilidad: ...

    def guardar_turno(self, solicitud: SolicitudTurno) -> int: ...

    def obtener_estado(self, turno_id: int) -> str: ...

    def obtener_para_cancelar(self, turno_id: int) -> TurnoParaCancelar: ...

    def obtener_email_cliente(self, turno_id: int) -> str: ...

    def obtener_tenant_id(self, turno_id: int) -> int: ...

    def cambiar_estado(
        self, turno_id: int, estado: EstadoTurno, actor: str, motivo: str, ahora: datetime
    ) -> None: ...

    def registrar_evento(
        self, turno_id: int, tipo: str, actor: str, datos: dict
    ) -> None: ...

    def registrar_notificacion(
        self, turno_id: int, canal: str, tipo: str, resultado
    ) -> None: ...


class ServicioReservas:
    def __init__(
        self,
        validador: ValidadorDisponibilidad,
        maquina: MaquinaEstadosTurno,
        notificador: Notificador,
        repositorio: RepositorioReservas,
        validador_cancelacion: ValidadorCancelacion,
        reloj=None,
    ):
        self.validador = validador
        self.maquina = maquina
        self.notificador = notificador
        self.repositorio = repositorio
        self.validador_cancelacion = validador_cancelacion
        self.reloj = reloj or datetime.now

    def reservar(self, solicitud: SolicitudTurno) -> int:
        contexto = self.repositorio.contexto_disponibilidad(solicitud)
        self.validador.validar(solicitud, contexto)

        turno_id = self.repositorio.guardar_turno(solicitud)
        self.repositorio.registrar_evento(
            turno_id,
            "TURNO_CREADO",
            "cliente",
            {"estado": EstadoTurno.PENDIENTE.value},
        )
        self._notificar(
            turno_id,
            solicitud.cliente_email,
            "CONFIRMACION",
            "Turno solicitado",
            f"Tu turno para el {solicitud.fecha} a las {solicitud.hora_inicio} fue solicitado.",
        )
        return turno_id

    def confirmar(self, turno_id: int, actor: str = "recepcionista") -> EstadoTurno:
        return self._cambiar_estado(
            turno_id,
            EstadoTurno.CONFIRMADO,
            actor,
            "confirmación del turno",
            "CONFIRMACION",
        )

    def cancelar(
        self, turno_id: int, actor: str = "cliente", motivo: str = "cancelación"
    ) -> EstadoTurno:
        self.validador_cancelacion.validar(
            self.repositorio.obtener_para_cancelar(turno_id)
        )
        return self._cambiar_estado(
            turno_id, EstadoTurno.CANCELADO, actor, motivo, "CANCELACION"
        )

    def _cambiar_estado(
        self,
        turno_id: int,
        destino: EstadoTurno,
        actor: str,
        motivo: str,
        tipo_aviso: str,
    ) -> EstadoTurno:
        actual = EstadoTurno(self.repositorio.obtener_estado(turno_id))
        nueva = self.maquina.transicionar(actual, destino)
        ahora = self.reloj()

        self.repositorio.cambiar_estado(turno_id, nueva, actor, motivo, ahora)
        self.repositorio.registrar_evento(
            turno_id,
            "ESTADO_CAMBIADO",
            actor,
            {
                "anterior": actual.value,
                "nuevo": nueva.value,
                "motivo": motivo,
            },
        )
        self._notificar(
            turno_id,
            self.repositorio.obtener_email_cliente(turno_id),
            tipo_aviso,
            f"Turno {nueva.value.lower()}",
            f"El estado de tu turno cambió a {nueva.value.lower()}.",
        )
        return nueva

    def _notificar(
        self, turno_id: int, destinatario: str, tipo: str, asunto: str, cuerpo: str
    ) -> None:
        aviso = Aviso(
            tenant_id=self.repositorio.obtener_tenant_id(turno_id),
            turno_id=turno_id,
            tipo=tipo,
            destinatario=destinatario,
            asunto=asunto,
            cuerpo=cuerpo,
        )
        resultado = self.notificador.enviar(aviso)
        self.repositorio.registrar_notificacion(
            turno_id, resultado.canal, tipo, resultado
        )
