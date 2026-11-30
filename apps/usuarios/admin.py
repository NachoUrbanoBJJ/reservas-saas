from django.contrib import admin

from .models import Perfil


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ("user", "tenant", "rol", "telefono")
    list_filter = ("tenant", "rol")
    search_fields = ("user__username", "user__email", "tenant__nombre")
    autocomplete_fields = ("user", "tenant")
