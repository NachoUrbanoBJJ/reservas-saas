# Stack y decisiones técnicas

## Stack elegido

| Capa | Tecnología | Por qué |
|---|---|---|
| Lenguaje | Python 3.14 | Ya lo tenés instalado; es el que usás en los otros proyectos |
| Framework | Django 6.1.x | Estable al 30/11/2026, soporta Python 3.14 y trae admin + auth + ORM |
| Base de datos | SQLite en desarrollo y en el primer deploy | Cero configuración y funciona en el disco persistente de PythonAnywhere; se migra a MySQL/Postgres cuando haya varios locales reales |
| Templates | Django templates + CSS propio + JS vanilla | Sin framework frontend que aprender; reutilizás lo que ya sabés del portafolio |
| Admin | Django admin | El dueño del local gestiona servicios, profesionales y horarios sin código: es el argumento de venta más fuerte |
| Formularios | Django forms + validación del dominio | El formulario muestra errores lindos; las reglas duras viven en `domain/` |
| Auth | `django.contrib.auth` + `Perfil` con rol | No reinventar login; el rol define qué ve cada usuario dentro del local |
| Email | SMTP en producción, backend `Console` en desarrollo | Permite probar sin credenciales y demostrar notificaciones sin gastar |
| PDF / CSV | `csv` nativo en MVP; WeasyPrint más adelante | Para comprobantes y reportes, recién cuando un cliente lo pida |
| Tests | pytest + pytest-django + Playwright | Igual esquema que Finanzas y Calculadora de Amigurumis |
| CI | GitHub Actions | Corre tests en cada push y es evidencia pública en el repo |
| Deploy | PythonAnywhere (WSGI) | Ya tenés cuenta, HTTPS y disco persistente; mismo procedimiento que Finanzas |
| Landing | GitHub Pages | Estática, gratis y ya publicada; apunta al demo de PythonAnywhere |

Versiones a fijar en `requirements.txt` al arrancar (congelar con `pip freeze` al cerrar cada fase).

## Decisiones (formato ADR corto)

**ADR-001 — Django en vez de FastAPI para este proyecto.**
FastAPI ya lo usaste en Finanzas. Django aporta el admin y el ORM con migraciones, que son justo lo que un cliente no técnico necesita para operar. Además te obliga a aprender un framework nuevo, que era el objetivo.

**ADR-002 — Multi-tenant por URL (`/<slug>/`), no por subdominio.**
Un subdominio por local exige configurar DNS y certificados por cliente. Con `slug` en la ruta, un solo deploy atiende todos y podés vender el SaaS sin infraestructura por cliente. Se puede migrar a subdominios después sin cambiar el modelo de datos.

**ADR-003 — POO en `domain/`, separada de los modelos.**
Si las reglas quedan dentro de `models.py`, quedarían atadas al ORM y no se podrían testear sin DB. La capa de dominio es la que se muestra como "código con criterio" en el portafolio.

**ADR-004 — SQLite primero, MySQL/PostgreSQL después.**
Para 2 o 3 locales de prueba, SQLite es suficiente y evita configurar otro servicio. Cuando haya clientes reales con concurrencia, se cambia el `DATABASES` de `settings.py` y se corre `migrate`; el código de dominio no cambia.

**ADR-005 — Sin pasarela de pago en el MVP.**
Cobrar por fuera (transferencia o Workana) permite vender antes de integrar MercadoPago/Stripe. La tabla `Plan` ya guarda precio para cuando se agregue.

**ADR-006 — Notificaciones con Strategy.**
Hoy `Console` + `Email`; mañana WhatsApp. Agregar un canal es una clase nueva, no un `if` dentro del servicio de reservas.

**ADR-007 — Cancelar tarde no borra el registro.**
Se guarda `CANCELADO_TARDE` para que el local vea el comportamiento y pueda cobrar penalización si quiere. Borrar el turno destruiría información valiosa.

**ADR-008 — Android queda como último bloque (B9).**
Toda operación pasa por `domain/servicios.py`, así que en el futuro se puede exponer como API REST y consumirla desde un celular sin reescribir reglas. No se agrega Django REST Framework ni una app móvil hasta tener clientes reales y el deploy funcionando.

## Fuera del alcance (por ahora)

- Pasarela de pago y facturación automática.
- Notificaciones por WhatsApp (requiere proveedor y aprobación de templates).
- App móvil nativa.
- Subdominios por local.
- Alta self-service sin aprobación (el superadmin revisa el primer alta).
