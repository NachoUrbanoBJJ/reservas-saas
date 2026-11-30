from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path

from apps.reservas.views import FichaLocalView, InicioView, ReservaConfirmadaView

urlpatterns = [
    path("", InicioView.as_view(), name="inicio"),
    path("admin/", admin.site.urls),
    path(
        "<slug:slug>/turno/<int:turno_id>/",
        ReservaConfirmadaView.as_view(),
        name="reserva_confirmada",
    ),
    path("<slug:slug>/", FichaLocalView.as_view(), name="ficha_local"),
]

# En desarrollo Django sirve las fotos subidas; en producción lo hace el servidor web.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
