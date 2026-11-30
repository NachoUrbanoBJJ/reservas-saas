"""Vistas públicas de la ficha del local."""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from django.views.generic import DetailView, RedirectView

from apps.locales.models import Tenant
from apps.reservas.disponibilidad import turnos_disponibles

DIAS_PUBLICADOS = 14


class InicioView(RedirectView):
    """La raíz lleva al primer local activo; si no hay ninguno, al admin."""

    permanent = False

    def get_redirect_url(self, *args, **kwargs):
        local = Tenant.objects.filter(activo=True).order_by("nombre").first()
        if local:
            return reverse("ficha_local", kwargs={"slug": local.slug})
        return reverse("admin:index")


class FichaLocalView(DetailView):
    """Ficha pública con servicios, profesionales y horarios libres."""

    model = Tenant
    template_name = "reservas/ficha_local.html"
    context_object_name = "local"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return Tenant.objects.filter(activo=True)

    def _elegir(self, opciones, parametro):
        valor = self.request.GET.get(parametro)
        if valor:
            for opcion in opciones:
                if str(opcion.pk) == valor:
                    return opcion
        return opciones[0] if opciones else None

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        local = self.object
        servicios = list(local.servicios.filter(activo=True))
        profesionales = list(local.profesionales.filter(activo=True))
        servicio = self._elegir(servicios, "servicio")
        profesional = self._elegir(profesionales, "profesional")

        hoy = timezone.localdate()
        agenda = []
        if servicio and profesional:
            for offset in range(DIAS_PUBLICADOS):
                fecha = hoy + timedelta(days=offset)
                agenda.append(
                    {
                        "fecha": fecha,
                        "horas": turnos_disponibles(
                            local.id,
                            servicio.id,
                            profesional.id,
                            fecha,
                            servicio.duracion_min,
                        ),
                    }
                )

        context.update(
            {
                "servicios": servicios,
                "profesionales": profesionales,
                "servicio": servicio,
                "profesional": profesional,
                "agenda": agenda,
                "hoy": hoy,
            }
        )
        return context
