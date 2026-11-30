"""Demostración: confirmar un turno existente."""

from django.core.management.base import BaseCommand, CommandError

from apps.reservas.servicios import confirmar
from domain.excepciones import DomainError


class Command(BaseCommand):
    help = "Confirma un turno pasando por la máquina de estados."

    def add_arguments(self, parser):
        parser.add_argument("turno_id", type=int)
        parser.add_argument("--actor", default="recepcionista")

    def handle(self, *args, **options):
        try:
            estado = confirmar(options["turno_id"], options["actor"])
        except DomainError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"Turno confirmado: {estado.value}"))
