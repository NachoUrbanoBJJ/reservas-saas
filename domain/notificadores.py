"""Canales de notificación intercambiables (Strategy / Composite)."""

from typing import Callable, Protocol

from .value_objects import Aviso, ResultadoEnvio


class Notificador(Protocol):
    def enviar(self, aviso: Aviso) -> ResultadoEnvio: ...


class NotificadorConsola:
    """Útil en desarrollo y en los tests: no necesita credenciales."""

    def enviar(self, aviso: Aviso) -> ResultadoEnvio:
        print(f"[{aviso.tipo}] {aviso.destinatario}: {aviso.asunto}")
        return ResultadoEnvio(canal="CONSOLA", exitoso=True)


class NotificadorEmail:
    """Recibe la función de envío por inyección para no depender de Django."""

    def __init__(self, enviar_correo: Callable[[str, str, str], None]):
        self._enviar_correo = enviar_correo

    def enviar(self, aviso: Aviso) -> ResultadoEnvio:
        try:
            self._enviar_correo(aviso.destinatario, aviso.asunto, aviso.cuerpo)
        except Exception as exc:
            return ResultadoEnvio(canal="EMAIL", exitoso=False, error=str(exc))
        return ResultadoEnvio(canal="EMAIL", exitoso=True)


class NotificadorCompuesto:
    """Prueba todos los canales configurados y junta los resultados."""

    def __init__(self, notificadores: list[Notificador]):
        self.notificadores = tuple(notificadores)

    def enviar(self, aviso: Aviso) -> ResultadoEnvio:
        resultados = [notificador.enviar(aviso) for notificador in self.notificadores]
        errores = [resultado.error for resultado in resultados if not resultado.exitoso]
        return ResultadoEnvio(
            canal="COMPUESTO",
            exitoso=not errores,
            error=" | ".join(errores),
        )
