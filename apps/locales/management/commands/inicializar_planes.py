from django.core.management.base import BaseCommand

from apps.locales.models import Plan


PLANES = [
    {
        "nombre": "Gratis",
        "precio_mensual": "0.00",
        "max_profesionales": 1,
        "max_turnos_mes": 30,
        "features": {"recordatorios": False, "qr": False, "reportes": False},
    },
    {
        "nombre": "Pro",
        "precio_mensual": "12000.00",
        "max_profesionales": 5,
        "max_turnos_mes": 500,
        "features": {"recordatorios": True, "qr": True, "reportes": True},
    },
]


class Command(BaseCommand):
    help = "Crea o actualiza los planes iniciales (Gratis y Pro)."

    def handle(self, *args, **options):
        for datos in PLANES:
            plan, creado = Plan.objects.update_or_create(
                nombre=datos["nombre"], defaults=datos
            )
            accion = "creado" if creado else "actualizado"
            self.stdout.write(self.style.SUCCESS(f"Plan {plan.nombre} {accion}."))
