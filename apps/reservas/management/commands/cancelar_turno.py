"""Demostración: cancelar un turno existente respetando el plazo."""

from django.core.management.base import BaseCommand, CommandError

from apps.reservas.servicios import cancelar
from domain.excepciones import DomainError


class Command(BaseCommand):
    help = "Cancela un turno validando la antelación configurada en el local."

    def add_arguments(self, parser):
        parser.add_argument("turno_id", type=int)
        parser.add_argument("--actor", default="cliente")
        parser.add_argument("--motivo", default="cancelación del cliente")

    def handle(self, *args, **options):
        try:
            estado = cancelar(
                options["turno_id"], options["actor"], options["motivo"]
            )
        except DomainError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"Turno cancelado: {estado.value}"))
