"""Módulo de validadores de la aplicación web."""
from src.web.validators.sector_validator import (
    normalizar_nombre_sector,
    buscar_sector_duplicado,
    verificar_nombre_duplicado,
    validar_edicion_sector,
    validar_creacion_sector,
)

__all__ = [
    "normalizar_nombre_sector",
    "buscar_sector_duplicado",
    "verificar_nombre_duplicado",
    "validar_edicion_sector",
    "validar_creacion_sector",
]

