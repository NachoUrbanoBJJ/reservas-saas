from django.contrib import admin

from .models import Plan, Tenant


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("nombre", "precio_mensual", "max_profesionales", "max_turnos_mes")
    search_fields = ("nombre",)


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("nombre", "slug", "plan", "activo", "creado_at")
    list_filter = ("activo", "plan")
    search_fields = ("nombre", "slug", "email_contacto")
    prepopulated_fields = {"slug": ("nombre",)}
    readonly_fields = ("creado_at",)
