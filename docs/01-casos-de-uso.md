# Casos de uso

## Actores

| Actor | Descripción |
|---|---|
| **Cliente** | Persona que reserva un turno. Puede ser anónimo (nombre, email y teléfono) o tener cuenta. |
| **Recepcionista** | Empleado del local: confirma, cancela, mueve turnos y ve la agenda. |
| **Dueño del local** | Configura servicios, profesionales, horarios, feriados y plan. |
| **Superadmin** | Interno: da de alta locales, suspensiones y soporte. |

## Reglas globales

- **R1 — Aislamiento:** todo dato pertenece a un local (`tenant`). Ninguna vista ni servicio puede mostrar datos de otro local.
- **R2 — Sin solapes:** no puede haber dos turnos activos para el mismo profesional, fecha y rango horario.
- **R3 — Horarios:** la validez se calcula en la zona horaria del local (por defecto `America/Argentina/Buenos_Aires`).
- **R4 — Estado:** `PENDIENTE → CONFIRMADO → COMPLETADO`; desde cualquier estado se puede cancelar respetando R5.
- **R5 — Cancelación:** el cliente puede cancelar hasta `minutos_cancelacion` antes del inicio (configurable por local, default 120).
- **R6 — Notificaciones:** todo cambio de estado dispara un intento de notificación; el fallo se registra y no revierte el turno.
- **R7 — Auditoría:** todo cambio de estado queda en un evento con actor, fecha y motivo.

## Listado

### CU-01 — Crear local (alta de tenant)
**Actor:** Dueño (self-service) o Superadmin. **Pre:** datos del negocio completos.
**Flujo:** cargar nombre → elegir slug → configurar zona horaria y email → crear perfil de dueño → local queda activo con plan gratuito.
**Resultado:** URL `/<slug>/` funcionando y usuario dueño con acceso al admin.
**Excepciones:** slug duplicado → rechazar; email inválido → rechazar.

### CU-02 — Configurar servicios
**Actor:** Dueño. **Flujo:** alta de servicio (nombre, duración, precio, activo) → edición → desactivación.
**Regla:** la duración debe ser múltiplo de 15 min y estar entre 15 y 480 min.

### CU-03 — Configurar profesionales y horarios
**Actor:** Dueño. **Flujo:** alta de profesional → cargar horario semanal por día → cargar excepciones (feriados/vacaciones).
**Regla:** `hora_fin > hora_inicio`; no se permiten dos franjas solapadas para el mismo profesional y día.

### CU-04 — Reservar turno
**Actor:** Cliente. **Pre:** servicio y profesional activos.
**Flujo:** elegir servicio → elegir profesional → elegir fecha y hora → completar datos → enviar.
**Reglas:** aplicar la cadena de reglas (horario, excepción, solape, antelación mínima, cupo del plan) **dentro de una transacción**. Si pasa: turno `PENDIENTE` + evento + notificación.
**Excepciones:** horario fuera de franja → `FueraDeHorario`; solape → `TurnoNoDisponible`; plan agotado → `LimiteDelPlan`.

### CU-05 — Confirmar turno
**Actor:** Recepcionista. **Pre:** turno `PENDIENTE`.
**Flujo:** ver agenda del día → confirmar → notificar al cliente.
**Regla:** solo se confirma si R2 sigue siendo válida en el momento de la confirmación.

### CU-06 — Cancelar turno
**Actor:** Cliente o Recepcionista. **Pre:** turno `PENDIENTE` o `CONFIRMADO`.
**Flujo:** solicitar cancelación → validar R5 → cambiar estado → notificar → liberar el slot.
**Excepción:** fuera del plazo → el sistema registra el intento y (si el local lo permite) pasa a `CANCELADO_TARDE` con aviso al recepcionista.

### CU-07 — Lista de espera
**Actor:** Cliente. **Pre:** slot solicitado no disponible.
**Flujo:** el sistema ofrece entrada en lista de espera → guarda servicio, profesional, fecha y datos del cliente → si el slot se libera, dispara notificación.
**Regla:** un mismo cliente no puede tener dos entradas activas para el mismo slot.

### CU-08 — Ver agenda
**Actor:** Recepcionista / Dueño. **Flujo:** elegir día o semana → ver turnos por profesional → filtrar por estado → abrir detalle.
**Regla:** la agenda siempre se filtra por el local del usuario autenticado.

### CU-09 — Check-in
**Actor:** Recepcionista. **Pre:** turno `CONFIRMADO`.
**Flujo:** escanear QR o buscar por apellido → marcar asistencia → estado `COMPLETADO`.
**Alternativa:** si no asistió, marcar `NO_SHOW` con motivo.

### CU-10 — Recordatorio automático
**Actor:** Sistema (job programado). **Pre:** turno `CONFIRMADO` y fecha próxima.
**Flujo:** el job busca turnos de las próximas 24 h → envía recordatorio → registra resultado.
**Nota:** en PythonAnywhere se ejecuta con un scheduled task; en local, con `manage.py enviar_recordatorios`.

### CU-11 — Cambiar plan
**Actor:** Dueño / Superadmin. **Flujo:** ver consumo (profesionales, turnos del mes) → cambiar de plan → aplicar límites nuevos.
**MVP:** sin pasarela de pago; el cobro se arregla por fuera y el superadmin habilita el plan.

### CU-12 — Reporte de ocupación
**Actor:** Dueño. **Flujo:** elegir rango de fechas → ver turnos confirmados, cancelados, no-show y ocupación por profesional.
**Salida:** tabla en pantalla y export CSV.

## Prioridad para el MVP

**CU-01, 02, 03, 04, 05, 06, 08** (alta de local, configuración, reserva con validación, confirmación, cancelación y agenda).
El resto entra en fases posteriores.
