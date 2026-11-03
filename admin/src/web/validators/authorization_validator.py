"""Validaciones del servidor para la autorización de pedidos."""
from datetime import date
from typing import Any, Dict, Optional, Tuple

from src.core.models.DetallePedido import TipoComidaEnum
from src.core.models.Pedido import EstadoPedidoEnum

COMIDAS_VALIDAS = {c.value for c in TipoComidaEnum}
ESTADOS_VALIDOS = {e.value for e in EstadoPedidoEnum}


def _es_entero_positivo(valor: Any) -> bool:
    """Verifica si un valor es un entero mayor a cero (rechaza booleanos)."""
    if isinstance(valor, bool):
        return False
    if isinstance(valor, int):
        return valor > 0
    return isinstance(valor, str) and valor.isdigit() and int(valor) > 0


def _parsear_fecha(valor: Optional[str]) -> Tuple[Optional[date], Optional[str]]:
    """Parsea una fecha en formato YYYY-MM-DD."""
    if not valor:
        return None, "La fecha es requerida."
    try:
        return date.fromisoformat(str(valor)), None
    except (ValueError, TypeError):
        return None, "Formato de fecha inválido. Utilice YYYY-MM-DD."


def validar_filtros_autorizacion(args: Any) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """Valida los query params para el listado de autorizaciones."""
    filtros: Dict[str, Any] = {}
    errores: Dict[str, str] = {}

    # Fechas
    for campo in ("fecha_desde", "fecha_hasta"):
        valor = args.get(campo)
        if valor:
            fecha_obj, err = _parsear_fecha(valor)
            if err:
                errores[campo] = err
            else:
                filtros[campo] = fecha_obj
    if "fecha_desde" in filtros and "fecha_hasta" in filtros:
        if filtros["fecha_desde"] > filtros["fecha_hasta"]:
            errores["fecha_desde"] = "fecha_desde no puede ser posterior a fecha_hasta."
    # Sector
    sector = args.get("sector_id") or args.get("sector")
    if sector:
        if _es_entero_positivo(sector):
            filtros["sector_id"] = int(sector)
        else:
            errores["sector_id"] = "El sector debe ser un ID numérico entero positivo."
    # Tipo de comida
    comida = args.get("tipo_comida")
    if comida:
        if comida.lower() in COMIDAS_VALIDAS:
            filtros["tipo_comida"] = TipoComidaEnum(comida.lower())
        else:
            errores["tipo_comida"] = f"Valores válidos: {sorted(COMIDAS_VALIDAS)}."
    # Tipo de menú
    menu = args.get("tipo_menu_id") or args.get("tipo_menu")
    if menu:
        if _es_entero_positivo(menu):
            filtros["tipo_menu_id"] = int(menu)
        else:
            errores["tipo_menu_id"] = "Debe ser un ID entero positivo."
    # Estado
    estado = args.get("estado")
    if estado:
        if estado.lower() in ESTADOS_VALIDOS:
            filtros["estado"] = EstadoPedidoEnum(estado.lower())
        else:
            errores["estado"] = f"Valores válidos: {sorted(ESTADOS_VALIDOS)}."

    # Paginación: el cliente elige la página; el tamaño lo define el ajuste del sistema
    valor = args.get("page")
    if valor is None:
        filtros["page"] = 1
    elif _es_entero_positivo(valor):
        filtros["page"] = int(valor)
    else:
        errores["page"] = "Debe ser un entero positivo."

    return filtros, errores

def validar_filtros_fechas_autorizacion(args: Any) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """Valida los query params para GET /api/authorization-dates (rango obligatorio)."""
    filtros: Dict[str, Any] = {}
    errores: Dict[str, str] = {}
    val_desde = args.get("fecha_desde")
    val_hasta = args.get("fecha_hasta")
    if not val_desde:
        errores["fecha_desde"] = "El parámetro 'fecha_desde' es obligatorio."
    else:
        f_desde, err = _parsear_fecha(val_desde)
        if err:
            errores["fecha_desde"] = err
        else:
            filtros["fecha_desde"] = f_desde

    if not val_hasta:
        errores["fecha_hasta"] = "El parámetro 'fecha_hasta' es obligatorio."
    else:
        f_hasta, err = _parsear_fecha(val_hasta)
        if err:
            errores["fecha_hasta"] = err
        else:
            filtros["fecha_hasta"] = f_hasta

    if "fecha_desde" in filtros and "fecha_hasta" in filtros:
        if filtros["fecha_desde"] > filtros["fecha_hasta"]:
            errores["fecha_desde"] = "fecha_desde no puede ser posterior a fecha_hasta."

    sector = args.get("sector_id") or args.get("sector")
    if sector:
        if _es_entero_positivo(sector):
            filtros["sector_id"] = int(sector)
        else:
            errores["sector_id"] = "El sector debe ser un ID numérico entero positivo."

    estado = args.get("estado")
    if estado:
        if estado.lower() in ESTADOS_VALIDOS:
            filtros["estado"] = EstadoPedidoEnum(estado.lower())
        else:
            errores["estado"] = f"Valores válidos: {sorted(ESTADOS_VALIDOS)}."

    return filtros, errores


def validar_payload_autorizacion(
    data: Optional[Dict[str, Any]],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Valida las resoluciones nominadas: [{"detalle_id": 1, "autorizado": true}, ...]."""
    if not isinstance(data, dict):
        return {}, {"body": "El cuerpo debe ser un objeto JSON válido."}

    detalles = data.get("detalles") or data.get("autorizaciones")
    if not isinstance(detalles, list) or len(detalles) == 0:
        return {}, {"detalles": "Debe enviar un listado 'detalles' con al menos una solicitud."}

    decisiones: Dict[int, bool] = {}
    for item in detalles:
        if not isinstance(item, dict):
            return {}, {"detalles": "Cada elemento debe ser un objeto con 'detalle_id' y 'autorizado'."}

        # Se usa el valor de 'detalle_id' si la clave existe; 'id' solo como alias
        d_id = item.get("detalle_id", item.get("id"))
        autorizado = item.get("autorizado")

        if not _es_entero_positivo(d_id) or not isinstance(autorizado, bool):
            return {}, {
                "detalles": "Cada item debe tener 'detalle_id' (entero) y 'autorizado' (booleano true/false)."
            }

        d_id = int(d_id)
        if d_id in decisiones:
            return {}, {"detalles": f"El detalle {d_id} está repetido en el listado."}
        decisiones[d_id] = autorizado

    fecha_modificacion = data.get("fecha_modificacion") or data.get("updated_at")
    return {"decisiones": decisiones, "fecha_modificacion": fecha_modificacion}, {}


def validar_payload_rechazo(data: Optional[Dict[str, Any]]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Valida el cuerpo para rechazar un pedido (motivo obligatorio en Etapa 2)."""
    if not isinstance(data, dict):
        return {}, {"motivo": "Debe enviar un JSON con el campo 'motivo'."}
    motivo = data.get("motivo") or data.get("motivo_rechazo")
    if not motivo or not str(motivo).strip():
        return {}, {"motivo": "El motivo de rechazo es obligatorio."}
    return {"motivo": str(motivo).strip()}, {}