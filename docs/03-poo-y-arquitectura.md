# POO y arquitectura

## Principio central

Los `models.py` de Django son **persistencia**, no la lógica de negocio. Las reglas viven en `domain/` como clases Python puras (sin importar Django), con tres beneficios: se testean sin base de datos, se pueden cambiar sin migraciones y son lo que se muestra en una entrevista para demostrar POO.

## Capas

```
templates / vistas  →  domain.servicios  →  domain.reglas / estados / notificadores
                              ↓
                        models (ORM)
```

Las vistas **nunca** validan reglas directamente: llaman a un servicio del dominio. El servicio valida, persiste a través del ORM y dispara notificaciones.

## Clases del dominio

### `domain/value_objects.py`

```python
@dataclass(frozen=True)
class RangoHorario:
    inicio: time
    fin: time
    def solapa(self, otro: "RangoHorario") -> bool: ...
    def duracion_min(self) -> int: ...

@dataclass(frozen=True)
class Dinero:
    monto: Decimal
    moneda: str = "ARS"
    def __add__(self, otro): ...
```

### `domain/reglas.py` — Strategy + Chain of Responsibility

```python
class ReglaDisponibilidad(Protocol):
    def validar(self, solicitud: SolicitudTurno) -> None: ...   # lanza DomainError

class ReglaHorarioSemanal: ...
class ReglaExcepciones: ...
class ReglaSinSolape: ...
class ReglaAntelacionCancelacion: ...
class ReglaCupoDelPlan: ...

class ValidadorDisponibilidad:
    def __init__(self, reglas: list[ReglaDisponibilidad]): ...
    def validar(self, solicitud) -> None: ...   # ejecuta todas; falla la primera
```

Cada regla es intercambiable: un local con otra política solo cambia la lista inyectada, sin tocar la vista ni el modelo.

### `domain/estados.py` — máquina de estados

```python
class EstadoTurno(Enum):
    PENDIENTE = "PENDIENTE"
    CONFIRMADO = "CONFIRMADO"
    COMPLETADO = "COMPLETADO"
    CANCELADO = "CANCELADO"
    CANCELADO_TARDE = "CANCELADO_TARDE"
    NO_SHOW = "NO_SHOW"

TRANSICIONES = {
    EstadoTurno.PENDIENTE: {EstadoTurno.CONFIRMADO, EstadoTurno.CANCELADO},
    EstadoTurno.CONFIRMADO: {EstadoTurno.COMPLETADO, EstadoTurno.CANCELADO, EstadoTurno.NO_SHOW},
    ...
}

def transicionar(actual, nueva):
    if nueva not in TRANSICIONES[actual]: raise TransicionInvalida(...)
```

### `domain/notificadores.py` — Strategy / Composite

```python
class Notificador(Protocol):
    def enviar(self, aviso: Aviso) -> ResultadoEnvio: ...

class NotificadorConsola: ...     # tests y desarrollo
class NotificadorEmail: ...       # SMTP en producción
class NotificadorCompuesto: ...   # Envía por todos los canales configurados
```

El fallo de un canal se registra (`Notificacion.estado = FALLIDA`) pero **no revierte** el turno (R6).

### `domain/servicios.py` — orquestación

```python
class ServicioReservas:
    def __init__(self, validador, notificador, repositorio): ...

    def reservar(self, solicitud: SolicitudTurno) -> Turno: ...
    def confirmar(self, turno_id, actor) -> None: ...
    def cancelar(self, turno_id, actor, motivo) -> None: ...
    def agenda(self, tenant_id, fecha) -> list[Turno]: ...
```

Flujo: validar → crear en transacción → registrar evento → notificar → devolver resultado. Las excepciones del dominio (`TurnoNoDisponible`, `FueraDeHorario`, `LimiteDelPlan`) se traducen a mensajes de formulario en la vista.

### `domain/excepciones.py`

`DomainError` (base), `TurnoNoDisponible`, `FueraDeHorario`, `AntelacionInsuficiente`, `TransicionInvalida`, `LimiteDelPlan`, `AccesoDenegado`.

## Aislamiento multi-local

- Middleware `TenantMiddleware`: lee el `slug` de la URL, lo guarda en `request.tenant` y lo fija en el hilo (`contextvars`).
- `Manager` personalizado `PorTenantManager`: todo `.objects` de modelos de negocio filtra automáticamente por el tenant activo.
- Superadmin: usa un manager explícito `objects_todos` y nunca el filtrado automático.
- Test obligatorio: un usuario del local A no puede ver ni modificar un turno del local B (devuelve 404, no 403, para no filtrar existencia).

## Estrategia de tests

| Nivel | Qué cubre | Herramienta | Base de datos |
|---|---|---|---|
| Unitario | reglas, estados, value objects, notificadores | pytest | No |
| Integración | servicios + ORM + middleware de tenant | pytest-django | SQLite en memoria |
| E2E | reserva → confirmación → cancelación desde el navegador | Playwright | SQLite temporal |

Objetivo inicial: **cobertura > 85% en `domain/`** y los 4 flujos críticos (CU-01, 04, 05, 06) en E2E.
