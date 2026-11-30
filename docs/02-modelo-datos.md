# Modelo de datos

Convención: todo modelo de negocio lleva `tenant` (ForeignKey a `Tenant`) salvo `Tenant` y `Plan`. Los `id` son `BigAutoField`. Las fechas se guardan en UTC y se muestran en la zona horaria del local.

## Tenant (local)

| Campo | Tipo | Restricción |
|---|---|---|
| `id` | BigAutoField | PK |
| `nombre` | CharField(120) | obligatorio |
| `slug` | SlugField(60) | **unique**, minúsculas, usado en la URL |
| `plan` | FK → Plan | obligatorio |
| `zona_horaria` | CharField(40) | default `America/Argentina/Buenos_Aires` |
| `email_contacto` | EmailField | obligatorio |
| `minutos_cancelacion` | PositiveSmallIntegerField | default 120 |
| `activo` | BooleanField | default `True` |
| `creado_at` | DateTimeField | auto_now_add |

## Plan

| Campo | Tipo | Restricción |
|---|---|---|
| `id` | BigAutoField | PK |
| `nombre` | CharField(40) | unique |
| `precio_mensual` | DecimalField(10,2) | >= 0 |
| `max_profesionales` | PositiveIntegerField | 0 = sin límite |
| `max_turnos_mes` | PositiveIntegerField | 0 = sin límite |
| `features` | JSONField | llaves booleanas (recordatorios, QR, reportes) |

Planes iniciales: `Gratis` (1 profesional, 30 turnos/mes), `Pro` (5 profesionales, 500 turnos/mes, recordatorios y reportes).

## Perfil (extensión de `auth.User`)

| Campo | Tipo | Restricción |
|---|---|---|
| `user` | FK → User | obligatorio |
| `tenant` | FK → Tenant | obligatorio |
| `rol` | CharField(20) | `DUENO`, `RECEPCIONISTA`, `CLIENTE` |
| `telefono` | CharField(30) | opcional |

**Restricción:** `UniqueConstraint(user, tenant)` — un mismo usuario tiene un solo perfil por local.
Un `User` puede tener varios `Perfil` (un mismo correo puede atender dos locales); la sesión activa define el `tenant` actual.

## Servicio

| Campo | Tipo | Restricción |
|---|---|---|
| `id` | BigAutoField | PK |
| `tenant` | FK → Tenant | obligatorio |
| `nombre` | CharField(80) | obligatorio |
| `descripcion` | TextField | opcional |
| `duracion_min` | PositiveSmallIntegerField | 15..480, múltiplo de 15 |
| `precio` | DecimalField(10,2) | >= 0 |
| `activo` | BooleanField | default `True` |
| `orden` | PositiveSmallIntegerField | para mostrar |

**Índice:** `(tenant, activo, orden)`.

## Profesional

| Campo | Tipo | Restricción |
|---|---|---|
| `id` | BigAutoField | PK |
| `tenant` | FK → Tenant | obligatorio |
| `nombre` | CharField(100) | obligatorio |
| `email` | EmailField | opcional |
| `user` | FK → User | nullable (si entra al sistema) |
| `activo` | BooleanField | default `True` |

**Índice:** `(tenant, activo)`.

## HorarioSemanal

| Campo | Tipo | Restricción |
|---|---|---|
| `id` | BigAutoField | PK |
| `tenant` | FK → Tenant | obligatorio |
| `profesional` | FK → Profesional | obligatorio |
| `dia_semana` | SmallIntegerField | 0=lunes … 6=domingo |
| `hora_inicio` | TimeField | obligatorio |
| `hora_fin` | TimeField | > `hora_inicio` |

**Restricción:** `UniqueConstraint(profesional, dia_semana, hora_inicio)` + validar solape de franjas en el servicio.

## ExcepcionHorario

| Campo | Tipo | Restricción |
|---|---|---|
| `id` | BigAutoField | PK |
| `tenant` | FK → Tenant | obligatorio |
| `profesional` | FK → Profesional | nullable (null = todo el local) |
| `fecha` | DateField | obligatorio |
| `motivo` | CharField(40) | `FERIADO`, `VACACIONES`, `OTRO` |
| `todo_el_dia` | BooleanField | default `True` |
| `hora_inicio` / `hora_fin` | TimeField | nullable si `todo_el_dia` |

**Índice:** `(tenant, fecha)`.

## Turno

| Campo | Tipo | Restricción |
|---|---|---|
| `id` | BigAutoField | PK |
| `tenant` | FK → Tenant | obligatorio |
| `servicio` | FK → Servicio | mismo tenant |
| `profesional` | FK → Profesional | mismo tenant |
| `cliente` | FK → User | nullable (reserva de invitado) |
| `cliente_nombre` | CharField(100) | obligatorio |
| `cliente_email` | EmailField | obligatorio |
| `cliente_telefono` | CharField(30) | opcional |
| `fecha` | DateField | obligatorio |
| `hora_inicio` / `hora_fin` | TimeField | `hora_fin = inicio + duracion` |
| `estado` | CharField(20) | `PENDIENTE`, `CONFIRMADO`, `COMPLETADO`, `CANCELADO`, `CANCELADO_TARDE`, `NO_SHOW` |
| `notas` | TextField | opcional |
| `creado_at` / `confirmado_at` / `cancelado_at` | DateTimeField | nullable salvo `creado_at` |

**Restricción clave:** `UniqueConstraint(profesional, fecha, hora_inicio, condition=estado NO en CANCELADOS)` — es el último candado contra dobles turnos, además de la validación en `domain/`.

**Índices:** `(tenant, fecha, estado)`, `(profesional, fecha)`.

## ListaEspera

| Campo | Tipo | Restricción |
|---|---|---|
| `id` | BigAutoField | PK |
| `tenant` | FK → Tenant | obligatorio |
| `servicio` / `profesional` / `fecha` | FK / DateField | obligatorio |
| `cliente_email` | EmailField | obligatorio |
| `notificado_at` | DateTimeField | nullable |
| `creado_at` | DateTimeField | auto_now_add |

**Restricción:** `UniqueConstraint(cliente_email, profesional, fecha)`.

## Notificacion

| Campo | Tipo | Restricción |
|---|---|---|
| `id` | BigAutoField | PK |
| `tenant` | FK → Tenant | obligatorio |
| `turno` | FK → Turno | obligatorio |
| `canal` | CharField(20) | `EMAIL`, `CONSOLA`, `WHATSAPP` (futuro) |
| `tipo` | CharField(30) | `CONFIRMACION`, `CANCELACION`, `RECORDATORIO` |
| `estado` | CharField(15) | `ENVIADA`, `FALLIDA` |
| `intentos` | PositiveSmallIntegerField | default 0 |
| `error` | TextField | nullable |
| `enviado_at` | DateTimeField | nullable |

## EventoAuditoria

| Campo | Tipo | Restricción |
|---|---|---|
| `id` | BigAutoField | PK |
| `tenant` | FK → Tenant | obligatorio |
| `turno` | FK → Turno | nullable |
| `tipo` | CharField(40) | `TURNO_CREADO`, `ESTADO_CAMBIADO`, etc. |
| `actor` | CharField(40) | `cliente`, `recepcionista`, `sistema` |
| `datos` | JSONField | estado anterior/nuevo, motivo |
| `creado_at` | DateTimeField | auto_now_add |

## Diagrama mental de relaciones

```
Plan 1 ──── N Tenant 1 ──── N Perfil ──── 1 User
Tenant 1 ──── N Servicio
Tenant 1 ──── N Profesional 1 ──── N HorarioSemanal / ExcepcionHorario
Tenant 1 ──── N Turno N ──── 1 Servicio / 1 Profesional
Turno 1 ──── N Notificacion / N EventoAuditoria
Tenant 1 ──── N ListaEspera
```
