from django.core.validators import MinValueValidator
from django.db import models


class Plan(models.Model):
    nombre = models.CharField(max_length=40, unique=True)
    precio_mensual = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )
    max_profesionales = models.PositiveIntegerField(
        default=1, help_text="0 significa sin límite"
    )
    max_turnos_mes = models.PositiveIntegerField(
        default=30, help_text="0 significa sin límite"
    )
    features = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "plan"
        verbose_name_plural = "planes"
        ordering = ["precio_mensual"]

    def __str__(self):
        return self.nombre


class Tenant(models.Model):
    nombre = models.CharField(max_length=120)
    slug = models.SlugField(max_length=60, unique=True, help_text="Se usa en la URL: /<slug>/")
    descripcion = models.TextField(
        blank=True, help_text="Texto que se muestra en la ficha pública del local"
    )
    foto = models.ImageField(
        upload_to="locales/",
        blank=True,
        null=True,
        help_text="Foto principal del local, usada también en el directorio de clientes",
    )
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="locales")
    zona_horaria = models.CharField(max_length=40, default="America/Argentina/Buenos_Aires")
    email_contacto = models.EmailField()
    minutos_cancelacion = models.PositiveSmallIntegerField(default=120)
    activo = models.BooleanField(default=True)
    creado_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "local"
        verbose_name_plural = "locales"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre
