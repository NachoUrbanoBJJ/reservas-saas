"""Formulario público de reserva.

No contiene reglas de negocio: solo comprueba que los datos pertenezcan al
local y que la hora siga apareciendo en el calendario. La decisión final la
toma ServicioReservas.reservar().
"""

from django import forms
from django.utils import timezone

from apps.reservas.disponibilidad import turnos_disponibles
from apps.locales.models import Tenant
from apps.reservas.models import Profesional, Servicio


class ReservaForm(forms.Form):
    servicio = forms.ModelChoiceField(
        queryset=Servicio.objects.none(), widget=forms.HiddenInput()
    )
    profesional = forms.ModelChoiceField(
        queryset=Profesional.objects.none(), widget=forms.HiddenInput()
    )
    fecha = forms.DateField(widget=forms.HiddenInput())
    hora = forms.TimeField(widget=forms.HiddenInput())
    cliente_nombre = forms.CharField(max_length=100, label="Nombre")
    cliente_email = forms.EmailField(label="Email")
    cliente_telefono = forms.CharField(max_length=30, required=False, label="Teléfono")

    def __init__(self, tenant: Tenant, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        self.fields["servicio"].queryset = tenant.servicios.filter(activo=True)
        self.fields["profesional"].queryset = tenant.profesionales.filter(activo=True)

    def clean(self):
        cleaned = super().clean()
        fecha = cleaned.get("fecha")
        hora = cleaned.get("hora")
        servicio = cleaned.get("servicio")
        profesional = cleaned.get("profesional")

        if fecha and fecha < timezone.localdate():
            self.add_error("fecha", "No se pueden reservar turnos pasados.")

        if fecha and hora and servicio and profesional:
            horas = turnos_disponibles(
                self.tenant.id, servicio.id, profesional.id, fecha, servicio.duracion_min
            )
            if hora not in horas:
                self.add_error("hora", "Ese horario ya no está disponible. Elegí otro.")
        return cleaned
