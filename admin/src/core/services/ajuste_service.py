"""Servicio de ajustes generales del sistema (registro único)."""
import re
from datetime import date, datetime, time, timedelta
from typing import List, Optional, Tuple

from src.core.database import db
from src.core.models.ConfiguracionSistema import ConfiguracionSistema

MAX_ITEMS_POR_PAGINA = 25
DEFAULT_ITEMS = 10
HORA_REGEX = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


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
    def horario_corte() -> str:
        """Hora límite del día anterior para carga y modificación de pedidos (HH:MM)"""
        return AjusteService._config().horario_corte

    @staticmethod
    def calcular_corte_fecha(fecha: date) -> datetime:
        """Calcula el datetime límite para una fecha dada (día anterior a horario_corte)."""
        horario_str = AjusteService.horario_corte()
        try:
            partes = horario_str.split(":")
            hora, minuto = int(partes[0]), int(partes[1])
        except (ValueError, IndexError, AttributeError):
            hora, minuto = 18, 0
        dia_limite = fecha - timedelta(days=1)
        return datetime.combine(dia_limite, time(hora, minuto))

    @staticmethod
    def fechas_con_corte_superado(fechas: List[date], ahora: Optional[datetime] = None) -> List[date]:
        """Devuelve las fechas pasadas o cuyo horario de corte ya fue superado según el horario del sistema."""
        if ahora is None:
            ahora = datetime.now()
        fechas_invalidas = []
        for f in fechas:
            corte_dt = AjusteService.calcular_corte_fecha(f)
            if ahora > corte_dt:
                fechas_invalidas.append(f)
        return fechas_invalidas

    @staticmethod
    def horarios_comida() -> dict:
        """Diccionario con los horarios de inicio y fin de cada comida"""
        cfg = AjusteService._config()
        return {
            "desayuno": {
                "inicio": cfg.desayuno_inicio,
                "fin": cfg.desayuno_fin,
            },
            "almuerzo": {
                "inicio": cfg.almuerzo_inicio,
                "fin": cfg.almuerzo_fin,
            },
            "merienda": {
                "inicio": cfg.merienda_inicio,
                "fin": cfg.merienda_fin,
            },
            "cena": {
                "inicio": cfg.cena_inicio,
                "fin": cfg.cena_fin,
            },
        }

    @staticmethod
    def todos() -> dict:
        """Ajustes completos listos para la API (GET /api/configuration)."""
        cfg = AjusteService._config()
        return {
            "items_por_pagina": AjusteService.items_por_pagina(),
            "modo_mantenimiento": cfg.modo_mantenimiento,
            "mensaje_mantenimiento": cfg.mensaje_mantenimiento,
            "horario_corte": cfg.horario_corte,
            "horarios_comida": AjusteService.horarios_comida(),
            # Alias por compatibilidad
            "mantenimiento_activo": cfg.modo_mantenimiento,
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

    @staticmethod
    def guardar_horario_corte(horario: str) -> Tuple[bool, Optional[str]]:
        """Valida y guarda el horario de corte (formato HH:MM)."""
        horario = (horario or "").strip()
        if not HORA_REGEX.match(horario):
            return False, "El horario de corte debe tener el formato HH:MM (ej. 18:00)."

        config = AjusteService._config()
        config.horario_corte = horario
        db.session.commit()
        return True, None

    @staticmethod
    def guardar_horarios_comida(horarios: dict) -> Tuple[bool, Optional[str]]:
        """Valida y guarda los horarios de inicio y fin de cada comida."""
        comidas = ("desayuno", "almuerzo", "merienda", "cena")
        config = AjusteService._config()

        for comida in comidas:
            datos = horarios.get(comida)
            if not isinstance(datos, dict):
                return False, f"Faltan los horarios para '{comida}'."
            inicio = (datos.get("inicio") or "").strip()
            fin = (datos.get("fin") or "").strip()

            if not HORA_REGEX.match(inicio) or not HORA_REGEX.match(fin):
                return False, f"Los horarios de '{comida}' deben tener el formato HH:MM."
            if inicio >= fin:
                return False, f"En '{comida}', el horario de inicio debe ser anterior al de fin."

            setattr(config, f"{comida}_inicio", inicio)
            setattr(config, f"{comida}_fin", fin)

        db.session.commit()
        return True, None


    @staticmethod
    def guardar_horario_corte(horario: str) -> Tuple[bool, Optional[str]]:
        """Valida y guarda el horario de corte (formato HH:MM)."""
        horario = (horario or "").strip()
        if not HORA_REGEX.match(horario):
            return False, "El horario de corte debe tener el formato HH:MM (ej. 18:00)."

        config = AjusteService._config()
        config.horario_corte = horario
        db.session.commit()
        return True, None

    @staticmethod
    def guardar_horarios_comida(horarios: dict) -> Tuple[bool, Optional[str]]:
        """Valida y guarda los horarios de inicio y fin de cada comida."""
        comidas = ("desayuno", "almuerzo", "merienda", "cena")
        config = AjusteService._config()

        for comida in comidas:
            datos = horarios.get(comida)
            if not isinstance(datos, dict):
                return False, f"Faltan los horarios para '{comida}'."
            inicio = (datos.get("inicio") or "").strip()
            fin = (datos.get("fin") or "").strip()

            if not HORA_REGEX.match(inicio) or not HORA_REGEX.match(fin):
                return False, f"Los horarios de '{comida}' deben tener el formato HH:MM."
            if inicio >= fin:
                return False, f"En '{comida}', el horario de inicio debe ser anterior al de fin."

            setattr(config, f"{comida}_inicio", inicio)
            setattr(config, f"{comida}_fin", fin)

        db.session.commit()
        return True, None