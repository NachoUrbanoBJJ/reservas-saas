"""Demostración: crear un turno pasando por todas las reglas del dominio."""

from datetime import date, time

from django.core.management.base import BaseCommand, CommandError

from apps.reservas.servicios import reservar
from domain.excepciones import DomainError
from domain.value_objects import SolicitudTurno


class Command(BaseCommand):
    help = "Reserva un turno aplicando horario, feriado, solape y cupo del plan."

    def add_arguments(self, parser):
        parser.add_argument("--tenant", type=int, required=True, help="ID del local")
        parser.add_argument("--servicio", type=int, required=True)
        parser.add_argument("--profesional", type=int, required=True)
        parser.add_argument("--fecha", required=True, help="AAAA-MM-DD")
        parser.add_argument("--hora", required=True, help="HH:MM")
        parser.add_argument("--duracion", type=int, default=30)
        parser.add_argument("--nombre", default="Cliente demo")
        parser.add_argument("--email", default="cliente@example.com")
        parser.add_argument("--telefono", default="")

    def handle(self, *args, **options):
        try:
            fecha = date.fromisoformat(options["fecha"])
            hora = time.fromisoformat(options["hora"])
        except ValueError as exc:
            raise CommandError("Usá fecha AAAA-MM-DD y hora HH:MM") from exc

        solicitud = SolicitudTurno(
            tenant_id=options["tenant"],
            servicio_id=options["servicio"],
            profesional_id=options["profesional"],
            fecha=fecha,
            hora_inicio=hora,
            duracion_min=options["duracion"],
            cliente_nombre=options["nombre"],
            cliente_email=options["email"],
            cliente_telefono=options["telefono"],
        )

        try:
            turno_id = reservar(solicitud)
        except DomainError as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(
            self.style.SUCCESS(f"Turno {turno_id} creado. Reglas: OK. Email abajo.")
        )
