from django.conf import settings
from django.db import models


class Perfil(models.Model):
    class Rol(models.TextChoices):
        DUENO = "DUENO", "Dueño"
        RECEPCIONISTA = "RECEPCIONISTA", "Recepcionista"
        CLIENTE = "CLIENTE", "Cliente"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfiles"
    )
    tenant = models.ForeignKey(
        "locales.Tenant", on_delete=models.CASCADE, related_name="perfiles"
    )
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.CLIENTE)
    telefono = models.CharField(max_length=30, blank=True)

    class Meta:
        verbose_name = "perfil"
        verbose_name_plural = "perfiles"
        ordering = ["tenant", "user"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "tenant"], name="perfil_unico_por_local"
            )
        ]
        indexes = [models.Index(fields=["tenant", "rol"])]

    def __str__(self):
        return f"{self.user} en {self.tenant} ({self.get_rol_display()})"
