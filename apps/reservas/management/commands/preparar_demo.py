"""Datos mínimos para demostrar el sistema sin cargar nada a mano."""

from datetime import time

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.locales.models import Plan, Tenant
from apps.reservas.models import HorarioSemanal, Profesional, Servicio


class Command(BaseCommand):
    help = "Crea el local demo, un servicio, un profesional y horarios de 9 a 12."

    @transaction.atomic
    def handle(self, *args, **options):
        plan, _ = Plan.objects.update_or_create(
            nombre="Gratis",
            defaults={
                "precio_mensual": "0.00",
                "max_profesionales": 1,
                "max_turnos_mes": 30,
            },
        )
        local, _ = Tenant.objects.update_or_create(
            slug="estudio-demo",
            defaults={
                "nombre": "Estudio Demo",
                "plan": plan,
                "email_contacto": "hola@estudiodemo.com",
                "minutos_cancelacion": 120,
            },
        )
        profesional, _ = Profesional.objects.update_or_create(
            tenant=local,
            nombre="Ana",
            defaults={"email": "ana@estudiodemo.com"},
        )
        servicio, _ = Servicio.objects.update_or_create(
            tenant=local,
            nombre="Corte",
            defaults={"duracion_min": 30, "precio": "1000.00"},
        )
        for dia in range(7):
            HorarioSemanal.objects.update_or_create(
                profesional=profesional,
                dia_semana=dia,
                hora_inicio=time(9, 0),
                defaults={"tenant": local, "hora_fin": time(12, 0)},
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Listo: local {local.slug}, profesional {profesional.nombre}, "
                f"servicio {servicio.nombre}, horarios 09:00-12:00."
            )
        )
