"""Vistas públicas de la ficha del local."""

from datetime import timedelta

from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.views.generic import DetailView, RedirectView

from apps.locales.models import Tenant
from apps.reservas.disponibilidad import turnos_disponibles
from apps.reservas.forms import ReservaForm
from apps.reservas.models import Turno
from apps.reservas.servicios import reservar
from domain.excepciones import DomainError
from domain.value_objects import SolicitudTurno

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

    def post(self, request, *args, **kwargs):
        """La misma ficha recibe la reserva y llama al servicio de B4."""
        self.object = self.get_object()
        form = ReservaForm(self.object, request.POST)
        if form.is_valid():
            datos = form.cleaned_data
            solicitud = SolicitudTurno(
                tenant_id=self.object.id,
                servicio_id=datos["servicio"].id,
                profesional_id=datos["profesional"].id,
                fecha=datos["fecha"],
                hora_inicio=datos["hora"],
                duracion_min=datos["servicio"].duracion_min,
                cliente_nombre=datos["cliente_nombre"],
                cliente_email=datos["cliente_email"],
                cliente_telefono=datos["cliente_telefono"],
            )
            try:
                turno_id = reservar(solicitud)
            except DomainError as exc:
                form.add_error(None, str(exc))
            else:
                return redirect(
                    "reserva_confirmada", slug=self.object.slug, turno_id=turno_id
                )
        return self.render_to_response(self.get_context_data(form=form))

    def _elegir(self, opciones, parametro):
        valor = self.request.GET.get(parametro)
        if valor:
            for opcion in opciones:
                if str(opcion.pk) == valor:
                    return opcion
        return opciones[0] if opciones else None

    def get_context_data(self, **kwargs):
        kwargs.setdefault("form", ReservaForm(self.object))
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


class ReservaConfirmadaView(DetailView):
    """Comprobante de la reserva recién creada, aislada por local."""

    model = Turno
    template_name = "reservas/reserva_confirmada.html"
    context_object_name = "turno"
    pk_url_kwarg = "turno_id"

    def get_queryset(self):
        return Turno.objects.filter(
            tenant__slug=self.kwargs["slug"], tenant__activo=True
        ).select_related("servicio", "profesional", "tenant")
