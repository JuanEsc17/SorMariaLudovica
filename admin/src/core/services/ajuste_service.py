"""Servicio de ajustes generales del sistema (registro único)."""
from typing import Optional, Tuple

from src.core.database import db
from src.core.models.ConfiguracionSistema import ConfiguracionSistema

MAX_ITEMS_POR_PAGINA = 25
DEFAULT_ITEMS = 10


class AjusteService:
    """Lectura y escritura de la configuración del sistema"""
    @staticmethod
    def _config() -> ConfiguracionSistema:
        """Devuelve el registro único, creándolo con sus defaults si no existe"""
        config = db.session.get(ConfiguracionSistema, 1)
        if config is None:
            config = ConfiguracionSistema(id=1, elementos_por_pagina=DEFAULT_ITEMS)
            db.session.add(config)
            db.session.commit()
        return config
    
    @staticmethod
    def items_por_pagina() -> int:
        """Cantidad de elementos por página para todos los listados"""
        valor = AjusteService._config().elementos_por_pagina
        return min(max(valor, 1), MAX_ITEMS_POR_PAGINA)

    @staticmethod
    def mantenimiento_activo() -> bool:
        """True si el sitio está en modo mantenimiento"""
        return AjusteService._config().modo_mantenimiento

    @staticmethod
    def mensaje_mantenimiento() -> str:
        """Mensaje que se muestra durante el mantenimiento"""
        return AjusteService._config().mensaje_mantenimiento

    @staticmethod
    def todos() -> dict:
        """Ajustes listos para la API (/api/configuration)."""
        return {
            "items_por_pagina": AjusteService.items_por_pagina(),
            "mantenimiento_activo": AjusteService.mantenimiento_activo(),
            "mensaje_mantenimiento": AjusteService.mensaje_mantenimiento(),
        }

    @staticmethod
    def guardar_preferencias(items) -> Tuple[bool, Optional[str]]:
        """Valida y guarda la cantidad de elementos por página."""
        try:
            items = int(items)
        except (TypeError, ValueError):
            return False, "La cantidad por página debe ser un número entero."
        if not 1 <= items <= MAX_ITEMS_POR_PAGINA:
            return False, f"La cantidad por página debe estar entre 1 y {MAX_ITEMS_POR_PAGINA}."

        config = AjusteService._config()
        config.elementos_por_pagina = items
        db.session.commit()
        return True, None

    @staticmethod
    def guardar_mantenimiento(activo: bool, mensaje: str) -> Tuple[bool, Optional[str]]:
        """Valida y guarda el modo mantenimiento y su mensaje."""
        mensaje = (mensaje or "").strip()
        if not mensaje or len(mensaje) > 255:
            return False, "El mensaje de mantenimiento es obligatorio (máximo 255 caracteres)."

        config = AjusteService._config()
        config.modo_mantenimiento = activo
        config.mensaje_mantenimiento = mensaje
        db.session.commit()
        return True, None