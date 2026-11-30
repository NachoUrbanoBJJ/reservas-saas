class DomainError(Exception):
    """Base de todos los errores de reglas de negocio."""


class TurnoNoDisponible(DomainError):
    """El slot ya está ocupado por otro turno activo."""


class FueraDeHorario(DomainError):
    """El turno cae fuera de una franja hábil o de una excepción."""


class AntelacionInsuficiente(DomainError):
    """Se intentó cancelar fuera del plazo permitido por el local."""


class TransicionInvalida(DomainError):
    """El cambio de estado no está permitido por la máquina de estados."""


class LimiteDelPlan(DomainError):
    """El local agotó los turnos o profesionales de su plan."""


class AccesoDenegado(DomainError):
    """El usuario no tiene permiso sobre el recurso del local."""
