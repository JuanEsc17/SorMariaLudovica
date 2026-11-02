"""Validaciones del servidor para pedidos de comidas (requests)."""
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from src.core.models.DetallePedido import TipoComidaEnum
from src.core.models.Pedido import EstadoPedidoEnum, PeriodicidadEnum

COMIDAS_VALIDAS = {c.value for c in TipoComidaEnum}
PERIODICIDADES_VALIDAS = {p.value for p in PeriodicidadEnum}


def _es_entero_positivo(valor: Any) -> bool:
    """Verifica si un valor es un entero mayor a cero"""
    if isinstance(valor, int) and valor > 0:
        return True
    if isinstance(valor, str) and valor.isdigit() and int(valor) > 0:
        return True
    return False


def _parsear_fecha(valor: Optional[str]) -> Tuple[Optional[date], Optional[str]]:
    """Parsea una fecha en formato ISO (YYYY-MM-DD)"""
    if not valor:
        return None, "La fecha es requerida."
    try:
        return date.fromisoformat(str(valor)), None
    except (ValueError, TypeError):
        return None, "Formato de fecha inválido. Utilice YYYY-MM-DD."


def validar_filtros_listado(args: Any) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """Valida los parámetros de consulta (query params) para listar pedidos"""
    filtros: Dict[str, Any] = {}
    errores: Dict[str, str] = {}
    #filtro fecha
    for campo in ("fecha_desde", "fecha_hasta"):
        valor = args.get(campo)
        if valor:
            fecha_obj, error = _parsear_fecha(valor)
            if error:
                errores[campo] = error
            else:
                filtros[campo] = fecha_obj

    if "fecha_desde" in filtros and "fecha_hasta" in filtros:
        if filtros["fecha_desde"] > filtros["fecha_hasta"]:
            errores["fecha_desde"] = "fecha_desde no puede ser posterior a fecha_hasta."
    #filtro comida
    comida = args.get("tipo_comida")
    if comida:
        comida_lower = comida.lower()
        if comida_lower in COMIDAS_VALIDAS:
            filtros["tipo_comida"] = TipoComidaEnum(comida_lower)
        else:
            errores["tipo_comida"] = f"Valores válidos: {list(COMIDAS_VALIDAS)}."
    #filtro estado
    estado = args.get("estado")
    if estado:
        estado_lower = estado.lower()
        if estado_lower in {e.value for e in EstadoPedidoEnum}:
            filtros["estado"] = EstadoPedidoEnum(estado_lower)
        else:
            errores["estado"] = f"Valores válidos: {[e.value for e in EstadoPedidoEnum]}."
    #filtro menu
    menu = args.get("tipo_menu_id")
    if menu:
        if _es_entero_positivo(menu):
            filtros["tipo_menu_id"] = int(menu)
        else:
            errores["tipo_menu_id"] = "Debe ser un entero positivo."

    valor = args.get("page")
    if valor is None:
            filtros["page"] = 1
    elif _es_entero_positivo(valor):
        filtros["page"] = int(valor)
    else:
        errores["page"] = "Debe ser un entero positivo."


    return filtros, errores


def validar_creacion_pedido(data: Optional[Dict[str, Any]]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Valida los datos enviados en el cuerpo JSON para dar de alta un pedido"""
    if not isinstance(data, dict):
        return {}, {"body": "El cuerpo de la solicitud debe ser un objeto JSON válido."}

    errores: Dict[str, Any] = {}
    limpio: Dict[str, Any] = {}

    # 1. Validar periodicidad
    periodicidad_raw = str(data.get("periodicidad", "")).lower().strip()
    if not periodicidad_raw:
        errores["periodicidad"] = "La periodicidad es obligatoria."
    elif periodicidad_raw not in PERIODICIDADES_VALIDAS:
        errores["periodicidad"] = f"Periodicidad inválida. Debe ser una de: {list(PERIODICIDADES_VALIDAS)}."
    else:
        limpio["periodicidad"] = PeriodicidadEnum(periodicidad_raw)

    # 2. Validar fechas
    # Se puede enviar "fecha" única o el rango "fecha_desde" y "fecha_hasta"
    fecha_unica = data.get("fecha")
    fecha_desde_raw = data.get("fecha_desde", fecha_unica)
    fecha_hasta_raw = data.get("fecha_hasta", fecha_unica)

    f_desde, err_desde = _parsear_fecha(fecha_desde_raw)
    f_hasta, err_hasta = _parsear_fecha(fecha_hasta_raw)

    if err_desde:
        errores["fecha_desde"] = err_desde
    if err_hasta:
        errores["fecha_hasta"] = err_hasta

    if f_desde and f_hasta:
        if f_desde > f_hasta:
            errores["fecha_rango"] = "La fecha de inicio no puede ser posterior a la fecha de fin."
        else:
            # Validar coherencia según periodicidad
            limpio["fecha_desde"] = f_desde
            limpio["fecha_hasta"] = f_hasta

            dias = (f_hasta - f_desde).days + 1
            if limpio.get("periodicidad") == PeriodicidadEnum.diaria and dias != 1:
                errores["fechas"] = "Para pedidos con periodicidad diaria, fecha_desde y fecha_hasta deben ser el mismo día."
            elif limpio.get("periodicidad") == PeriodicidadEnum.semanal and dias > 7:
                errores["fechas"] = "Para pedidos semanales, el rango de fechas no puede superar los 7 días."
            elif limpio.get("periodicidad") == PeriodicidadEnum.mensual and dias > 31:
                errores["fechas"] = "Para pedidos mensuales, el rango de fechas no puede superar los 31 días."

    # 3. Validar comidas y comensales
    # Acepta "comidas" o "detalle" como nombre de clave
    comidas_data = data.get("comidas") or data.get("detalle")
    if not isinstance(comidas_data, dict):
        errores["comidas"] = "Debe proporcionar el detalle por comidas como un objeto con listas de IDs de personas."
    else:
        comidas_limpias: Dict[TipoComidaEnum, List[int]] = {}
        errores_comidas: Dict[str, str] = {}
        total_personas_cargadas = 0

        for comida_str, personas_ids in comidas_data.items():
            comida_lower = str(comida_str).lower().strip()
            if comida_lower not in COMIDAS_VALIDAS:
                errores_comidas[comida_str] = f"Tipo de comida desconocido. Permitidos: {list(COMIDAS_VALIDAS)}."
                continue

            if not isinstance(personas_ids, list):
                errores_comidas[comida_str] = "La lista de personas debe ser un array de IDs numéricos."
                continue

            ids_limpios: List[int] = []
            for item in personas_ids:
                if _es_entero_positivo(item):
                    ids_limpios.append(int(item))
                else:
                    errores_comidas[comida_str] = f"El ID de persona '{item}' no es válido."
                    break

            # Evitar personas duplicadas para la misma comida dentro del mismo envío
            if len(ids_limpios) != len(set(ids_limpios)):
                errores_comidas[comida_str] = "No se permiten personas repetidas en la misma comida."
                continue

            comidas_limpias[TipoComidaEnum(comida_lower)] = ids_limpios
            total_personas_cargadas += len(ids_limpios)

        if errores_comidas:
            errores["comidas"] = errores_comidas
        elif total_personas_cargadas == 0:
            errores["comidas"] = "Debe incluir al menos una persona en al menos una comida para crear el pedido."
        else:
            limpio["comidas"] = comidas_limpias

    return limpio, errores


def validar_modificacion_pedido(data: Optional[Dict[str, Any]]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Valida los datos enviados en el cuerpo JSON para modificar un pedido existente (un único día)."""
    if not isinstance(data, dict):
        return {}, {"body": "El cuerpo de la solicitud debe ser un objeto JSON válido."}

    errores: Dict[str, Any] = {}
    limpio: Dict[str, Any] = {}

    # 1. Periodicidad (opcional en PUT, por defecto diaria para pedidos individuales)
    if "periodicidad" in data and data["periodicidad"] is not None:
        periodicidad_raw = str(data["periodicidad"]).lower().strip()
        if periodicidad_raw not in PERIODICIDADES_VALIDAS:
            errores["periodicidad"] = f"Periodicidad inválida. Debe ser una de: {list(PERIODICIDADES_VALIDAS)}."
        else:
            limpio["periodicidad"] = PeriodicidadEnum(periodicidad_raw)
    else:
        limpio["periodicidad"] = PeriodicidadEnum.diaria

    # 2. Fechas (opcional en PUT; si se envían, deben coincidir en un único día)
    fecha_unica = data.get("fecha")
    fecha_desde_raw = data.get("fecha_desde", fecha_unica)
    fecha_hasta_raw = data.get("fecha_hasta", fecha_unica)

    if fecha_desde_raw is not None or fecha_hasta_raw is not None:
        f_desde, err_desde = _parsear_fecha(fecha_desde_raw)
        f_hasta, err_hasta = _parsear_fecha(fecha_hasta_raw)
        if err_desde:
            errores["fecha_desde"] = err_desde
        if err_hasta:
            errores["fecha_hasta"] = err_hasta
        if f_desde and f_hasta:
            if f_desde != f_hasta:
                errores["fechas"] = "Al modificar un pedido individual, la fecha debe ser un único día."
            else:
                limpio["fecha_desde"] = f_desde
                limpio["fecha_hasta"] = f_hasta

    # 3. Validar comidas y comensales
    comidas_data = data.get("comidas") or data.get("detalle")
    if not isinstance(comidas_data, dict):
        errores["comidas"] = "Debe proporcionar el detalle por comidas como un objeto con listas de IDs de personas."
    else:
        comidas_limpias: Dict[TipoComidaEnum, List[int]] = {}
        errores_comidas: Dict[str, str] = {}
        total_personas_cargadas = 0

        for comida_str, personas_ids in comidas_data.items():
            comida_lower = str(comida_str).lower().strip()
            if comida_lower not in COMIDAS_VALIDAS:
                errores_comidas[comida_str] = f"Tipo de comida desconocido. Permitidos: {list(COMIDAS_VALIDAS)}."
                continue

            if not isinstance(personas_ids, list):
                errores_comidas[comida_str] = "La lista de personas debe ser un array de IDs numéricos."
                continue

            ids_limpios: List[int] = []
            for item in personas_ids:
                if _es_entero_positivo(item):
                    ids_limpios.append(int(item))
                else:
                    errores_comidas[comida_str] = f"El ID de persona '{item}' no es válido."
                    break

            # Evitar personas duplicadas para la misma comida dentro del mismo envío
            if len(ids_limpios) != len(set(ids_limpios)):
                errores_comidas[comida_str] = "No se permiten personas repetidas en la misma comida."
                continue

            comidas_limpias[TipoComidaEnum(comida_lower)] = ids_limpios
            total_personas_cargadas += len(ids_limpios)

        if errores_comidas:
            errores["comidas"] = errores_comidas
        elif total_personas_cargadas == 0:
            errores["comidas"] = "Debe incluir al menos una persona en al menos una comida para modificar el pedido."
        else:
            limpio["comidas"] = comidas_limpias

    return limpio, errores
