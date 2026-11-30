"""Adaptador de notificaciones entre Django y el dominio."""

from django.conf import settings
from django.core.mail import send_mail

from domain.notificadores import NotificadorEmail


class NotificadorDjango(NotificadorEmail):
    """Usa django.core.mail pero mantiene la interfaz del dominio.

    Hereda de NotificadorEmail para reutilizar el manejo de errores: si el
    envío falla, devuelve ResultadoEnvio(exitoso=False) y el turno sigue.
    """

    def __init__(self):
        super().__init__(self._enviar)

    @staticmethod
    def _enviar(destinatario, asunto, cuerpo):
        send_mail(
            asunto,
            cuerpo,
            settings.DEFAULT_FROM_EMAIL,
            [destinatario],
            fail_silently=False,
        )
