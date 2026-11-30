from django.core.exceptions import ValidationError


def validar_multiplo_de_15(value):
    """La duración de un servicio debe caer sobre una cuña horaria de 15 minutos."""
    if value % 15 != 0:
        raise ValidationError("La duración debe ser múltiplo de 15 minutos.")
