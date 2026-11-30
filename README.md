# Reservas SaaS — sistema multi-local de turnos

**Estado:** Fase 0 — definición (sin código todavía).

## La idea

Un sistema de reservas de turnos **multi-local**: un solo deploy atiende a varios negocios chicos (barbería, estudio de yoga, fisioterapia, tattoo, academia), cada uno con su propia URL, sus profesionales, sus horarios y sus reglas.

Se puede explotar de dos maneras:

1. **Como SaaS:** suscripción mensual por local (plan gratis para 1 local y 30 turnos/mes; plan pago para más).
2. **Como trabajo para cliente:** se presenta a un local real, se le arma su instancia y se cobra la implementación + mantenimiento.

## Problema que resuelve

Hoy esos negocios reservan por WhatsApp o planillas: se olvidan turnos, se superponen dos clientes con el mismo profesional, no hay registro de quién confirmó y nadie recuerda los horarios de feriados. El sistema centraliza la agenda, aplica reglas y deja evidencia de cada cambio.

## Documentación

| Archivo | Contenido |
|---|---|
| `docs/01-casos-de-uso.md` | Actores, reglas de negocio y CU-01 a CU-12 |
| `docs/02-modelo-datos.md` | Entidades, campos, relaciones, restricciones e índices |
| `docs/03-poo-y-arquitectura.md` | Capas, clases del dominio, patrones y estrategia de tests |
| `docs/04-stack-y-decisiones.md` | Tecnologías y por qué cada decisión |
| `docs/05-roadmap.md` | Bloques B0 a B9, entregables y criterios de salida |

Android queda previsto como **bloque B9, el último**: primero se valida el sistema con locales reales y API REST, y recién después se arma la app móvil sobre la misma capa de dominio.

## Puesta en marcha

```bash
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py inicializar_planes
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Tests: `.\.venv\Scripts\python.exe -m pytest`.

## Estructura prevista del proyecto

```
reservas-saas/
├── config/              # settings, urls, wsgi (proyecto Django)
├── apps/
│   ├── locales/         # Tenant, Planes, alta de local
│   ├── reservas/        # Servicio, Profesional, Turno, Agenda
│   └── usuarios/        # Perfil con rol por local
├── domain/              # POO pura: reglas, estados, notificadores, servicios
│   ├── value_objects.py
│   ├── reglas.py
│   ├── estados.py
│   ├── excepciones.py
│   ├── notificadores.py
│   └── servicios.py
├── templates/
├── static/
├── tests/
│   ├── unit/            # domain, sin base de datos
│   └── integration/     # Django + ORM
├── requirements.txt
├── requirements-dev.txt
└── manage.py
```

## Enlaces (a completar)

- Repo: `github.com/NachoUrbanoBJJ/reservas-saas`
- Demo en vivo: PythonAnywhere (mismo esquema que Finanzas Personales)
- Landing estática: GitHub Pages (`NachoUrbanoBJJ.github.io/reservas-saas/`)
