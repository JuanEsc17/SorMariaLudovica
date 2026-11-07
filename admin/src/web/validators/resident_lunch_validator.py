"""Validaciones para la generación automática de almuerzos de residentes."""
from datetime import date
from typing import Any, Dict, List, Optional, Tuple


def _es_entero_positivo(valor: Any) -> bool:
    """Verifica si un valor es un entero mayor a cero."""
    if isinstance(valor, int) and valor > 0:
        return True
    if isinstance(valor, str) and valor.isdigit() and int(valor) > 0:
        return True
    return False


def _parsear_fecha(valor: Optional[str]) -> Tuple[Optional[date], Optional[str]]:
    """Parsea una fecha en formato ISO (YYYY-MM-DD)."""
    if not valor:
        return None, "La fecha es requerida."
    try:
        return date.fromisoformat(str(valor).strip()), None
    except (ValueError, TypeError):
        return None, "Formato de fecha inválido. Utilice YYYY-MM-DD."


def validar_payload_almuerzos_residentes(
    data: Optional[Dict[str, Any]],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Valida el cuerpo JSON para generar almuerzos de residentes.

    Acepta:
      - 'fecha' (día único) o bien 'fecha_desde' y 'fecha_hasta' (rango).
      - 'excluidos' o 'personas_excluidas': lista opcional de IDs (enteros positivos).
    """
    if not isinstance(data, dict):
        return {}, {"body": "El cuerpo de la solicitud debe ser un objeto JSON válido."}

    errores: Dict[str, Any] = {}
    limpio: Dict[str, Any] = {}

    fecha_unica = data.get("fecha")
    fecha_desde_raw = data.get("fecha_desde", fecha_unica)
    fecha_hasta_raw = data.get("fecha_hasta", fecha_unica)

    if not fecha_desde_raw and not fecha_hasta_raw:
        errores["fechas"] = "Debe indicar 'fecha' o un rango con 'fecha_desde' y 'fecha_hasta'."
    else:
        f_desde, err_desde = _parsear_fecha(fecha_desde_raw)
        f_hasta, err_hasta = _parsear_fecha(fecha_hasta_raw)

        if err_desde:
            errores["fecha_desde"] = err_desde
        if err_hasta:
            errores["fecha_hasta"] = err_hasta

        if f_desde and f_hasta:
            if f_desde > f_hasta:
                errores["fechas"] = "fecha_desde no puede ser posterior a fecha_hasta."
            else:
                limpio["fecha_desde"] = f_desde
                limpio["fecha_hasta"] = f_hasta

    # Exclusiones opcionales
    excluidos_raw = data.get("excluidos") or data.get("personas_excluidas") or data.get("exclude_ids")
    if excluidos_raw is not None:
        if not isinstance(excluidos_raw, list):
            errores["excluidos"] = "La lista de personas a excluir debe ser un arreglo de IDs numéricos."
        else:
            ids_limpios: List[int] = []
            for item in excluidos_raw:
                if _es_entero_positivo(item):
                    ids_limpios.append(int(item))
                else:
                    errores["excluidos"] = f"El ID de persona '{item}' no es válido. Debe ser un entero positivo."
                    break
            limpio["excluidos"] = list(set(ids_limpios))
    else:
        limpio["excluidos"] = []

    return limpio, errores

