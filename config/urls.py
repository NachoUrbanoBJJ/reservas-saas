from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from apps.reservas.views import (
    AgendaView,
    FichaLocalView,
    InicioView,
    ReservaConfirmadaView,
)

urlpatterns = [
    path("", InicioView.as_view(), name="inicio"),
    path("admin/", admin.site.urls),
    path(
        "accounts/login/",
        LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("accounts/logout/", LogoutView.as_view(), name="logout"),
    path("<slug:slug>/agenda/", AgendaView.as_view(), name="agenda"),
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
