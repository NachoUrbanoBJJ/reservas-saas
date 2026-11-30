import datetime
from decimal import Decimal

import pytest

from domain.estados import EstadoTurno, MaquinaEstadosTurno
from domain.excepciones import (
    AntelacionInsuficiente,
    FueraDeHorario,
    LimiteDelPlan,
    TransicionInvalida,
    TurnoNoDisponible,
)
from domain.notificadores import NotificadorCompuesto, NotificadorEmail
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
from domain.value_objects import (
    Aviso,
    ContextoDisponibilidad,
    Dinero,
    ExcepcionHorarioVO,
    RangoHorario,
    SlotOcupado,
    SolicitudTurno,
    TurnoParaCancelar,
)

FECHA = datetime.date(2026, 12, 15)
INICIO = datetime.time(10, 0)
FRANJA = RangoHorario(datetime.time(9, 0), datetime.time(12, 0))


def nueva_solicitud():
    return SolicitudTurno(
        tenant_id=1,
        servicio_id=1,
        profesional_id=1,
        fecha=FECHA,
        hora_inicio=INICIO,
        duracion_min=30,
        cliente_nombre="Ana",
        cliente_email="ana@example.com",
    )


def fallar_envio(*_args):
    raise RuntimeError("SMTP caído")


class RepositorioFalso:
    def __init__(self, contexto=None, estado="PENDIENTE", ahora=None, minutos=120):
        self.contexto = contexto or ContextoDisponibilidad()
        self.estado = estado
        self.ahora = ahora or datetime.datetime(2026, 12, 14, 9, 0)
        self.minutos = minutos
        self.turno_id = None
        self.eventos = []
        self.notificaciones = []

    def contexto_disponibilidad(self, solicitud):
        return self.contexto

    def guardar_turno(self, solicitud):
        self.turno_id = 42
        return 42

    def obtener_estado(self, turno_id):
        return self.estado

    def obtener_para_cancelar(self, turno_id):
        return TurnoParaCancelar(
            FECHA, INICIO, self.estado, self.minutos, self.ahora
        )

    def obtener_email_cliente(self, turno_id):
        return "ana@example.com"

    def obtener_tenant_id(self, turno_id):
        return 1

    def cambiar_estado(self, turno_id, estado, actor, motivo, ahora):
        self.estado = estado.value

    def registrar_evento(self, turno_id, tipo, actor, datos):
        self.eventos.append((tipo, actor, datos))

    def registrar_notificacion(self, turno_id, canal, tipo, resultado):
        self.notificaciones.append((canal, tipo, resultado))


def construir_servicio(repositorio, notificador=None, ahora=None):
    validador = ValidadorDisponibilidad(
        [
            ReglaHorarioSemanal(),
            ReglaExcepciones(),
            ReglaSinSolape(),
            ReglaCupoDelPlan(),
        ]
    )
    cancelacion = ValidadorCancelacion([ReglaAntelacionCancelacion()])
    return ServicioReservas(
        validador=validador,
        maquina=MaquinaEstadosTurno(),
        notificador=notificador or NotificadorEmail(lambda *_: None),
        repositorio=repositorio,
        validador_cancelacion=cancelacion,
        reloj=ahora or (lambda: datetime.datetime(2026, 12, 14, 9, 0)),
    )


# --- Objetos de valor ---

def test_rango_horario_detecta_solapes_y_duracion():
    otro = RangoHorario(datetime.time(10, 30), datetime.time(11, 0))
    assert FRANJA.solapa(otro)
    assert FRANJA.contiene(otro)
    assert not otro.contiene(FRANJA)
    assert FRANJA.duracion_min() == 180


def test_dinero_suma_y_rechaza_otra_moneda():
    assert str(Dinero(Decimal("10.50")) + Dinero(Decimal("2.50"))) == "13.00 ARS"
    with pytest.raises(ValueError):
        Dinero(Decimal("10")) + Dinero(Decimal("2"), "USD")


def test_solicitud_calcula_hora_fin_y_rango():
    solicitud = nueva_solicitud()
    assert solicitud.hora_fin == datetime.time(10, 30)
    assert solicitud.rango.fin == datetime.time(10, 30)


# --- Reglas ---

def test_reservar_respeta_reglas_y_registra_evento_y_notificacion():
    contexto = ContextoDisponibilidad(franjas=(FRANJA,))
    repo = RepositorioFalso(contexto)
    assert construir_servicio(repo).reservar(nueva_solicitud()) == 42
    assert repo.estado == "PENDIENTE"
    assert repo.eventos[0][0] == "TURNO_CREADO"
    assert repo.notificaciones[0][1] == "CONFIRMACION"
    assert repo.notificaciones[0][2].exitoso


def test_reservar_rechaza_horario_fuera_de_franja():
    contexto = ContextoDisponibilidad(
        franjas=(RangoHorario(datetime.time(8, 0), datetime.time(9, 0)),)
    )
    with pytest.raises(FueraDeHorario):
        construir_servicio(RepositorioFalso(contexto)).reservar(nueva_solicitud())


def test_reservar_rechaza_feriado():
    contexto = ContextoDisponibilidad(
        franjas=(FRANJA,), excepciones=(ExcepcionHorarioVO(FECHA, True),)
    )
    with pytest.raises(FueraDeHorario):
        construir_servicio(RepositorioFalso(contexto)).reservar(nueva_solicitud())


def test_reservar_rechaza_excepcion_parcial_que_solapa():
    parcial = ExcepcionHorarioVO(
        FECHA, False, RangoHorario(datetime.time(10, 15), datetime.time(11, 0))
    )
    contexto = ContextoDisponibilidad(franjas=(FRANJA,), excepciones=(parcial,))
    with pytest.raises(FueraDeHorario):
        construir_servicio(RepositorioFalso(contexto)).reservar(nueva_solicitud())


def test_reservar_rechaza_slot_ocupado():
    ocupado = SlotOcupado(FECHA, RangoHorario(INICIO, datetime.time(10, 30)))
    contexto = ContextoDisponibilidad(franjas=(FRANJA,), turnos_activos=(ocupado,))
    repo = RepositorioFalso(contexto)
    with pytest.raises(TurnoNoDisponible):
        construir_servicio(repo).reservar(nueva_solicitud())
    assert repo.turno_id is None


def test_reservar_rechaza_cupo_agotado_del_plan():
    contexto = ContextoDisponibilidad(franjas=(FRANJA,), max_turnos_mes=1, turnos_del_mes=1)
    with pytest.raises(LimiteDelPlan):
        construir_servicio(RepositorioFalso(contexto)).reservar(nueva_solicitud())


# --- Máquina de estados y servicios ---

def test_confirmar_cambia_estado_y_avisa():
    repo = RepositorioFalso()
    resultado = construir_servicio(repo).confirmar(42, "recepcionista")
    assert resultado == EstadoTurno.CONFIRMADO
    assert repo.estado == "CONFIRMADO"
    assert repo.eventos[0][1] == "recepcionista"
    assert repo.eventos[0][2]["nuevo"] == "CONFIRMADO"
    assert repo.notificaciones[0][1] == "CONFIRMACION"


def test_no_se_puede_confirmar_un_turno_cancelado():
    repo = RepositorioFalso(estado="CANCELADO")
    with pytest.raises(TransicionInvalida):
        construir_servicio(repo).confirmar(42)
    assert repo.estado == "CANCELADO"


def test_maquina_expone_transiciones_posibles():
    maquina = MaquinaEstadosTurno()
    assert EstadoTurno.CONFIRMADO in maquina.estados_posibles(EstadoTurno.PENDIENTE)
    assert maquina.estados_posibles(EstadoTurno.COMPLETADO) == set()


def test_cancelar_dentro_del_plazo():
    repo = RepositorioFalso(ahora=datetime.datetime(2026, 12, 15, 7, 0))
    assert construir_servicio(repo).cancelar(42) == EstadoTurno.CANCELADO
    assert repo.estado == "CANCELADO"
    assert repo.notificaciones[0][1] == "CANCELACION"


def test_cancelar_fuera_del_plazo_no_cambia_estado():
    repo = RepositorioFalso(ahora=datetime.datetime(2026, 12, 15, 9, 0))
    with pytest.raises(AntelacionInsuficiente):
        construir_servicio(repo).cancelar(42)
    assert repo.estado == "PENDIENTE"
    assert repo.notificaciones == []


# --- Notificaciones ---

def test_fallo_del_canal_no_revierte_el_cambio_de_estado():
    repo = RepositorioFalso()
    servicio = construir_servicio(repo, NotificadorEmail(fallar_envio))
    assert servicio.confirmar(42) == EstadoTurno.CONFIRMADO
    assert repo.estado == "CONFIRMADO"
    assert repo.notificaciones[0][2].exitoso is False
    assert "SMTP caído" in repo.notificaciones[0][2].error


def test_notificador_compuesto_reporta_fallo_parcial():
    aviso = Aviso(1, 42, "CONFIRMACION", "ana@example.com", "Hola", "Mensaje")
    compuesto = NotificadorCompuesto(
        [NotificadorEmail(fallar_envio), NotificadorEmail(lambda *_: None)]
    )
    resultado = compuesto.enviar(aviso)
    assert resultado.exitoso is False
    assert "SMTP caído" in resultado.error


def test_notificador_compuesto_con_todos_ok():
    aviso = Aviso(1, 42, "CONFIRMACION", "ana@example.com", "Hola", "Mensaje")
    resultado = NotificadorCompuesto(
        [NotificadorEmail(lambda *_: None), NotificadorEmail(lambda *_: None)]
    ).enviar(aviso)
    assert resultado.exitoso is True
