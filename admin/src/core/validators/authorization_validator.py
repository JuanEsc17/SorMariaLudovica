"""Validaciones del servidor para la autorización de pedidos"""
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from src.core.models.DetallePedido import TipoComidaEnum
from src.core.models.Pedido import EstadoPedidoEnum
from src.core.services.ajuste_service import AjusteService

COMIDAS_VALIDAS = {c.value for c in TipoComidaEnum}


def _es_entero_positivo(valor: Any) -> bool:
    #verifica si un valor es un entero mayor a cero
    if isinstance(valor, int) and valor > 0:
        return True
    if isinstance(valor, str) and valor.isdigit() and int(valor) > 0:
        return True
    return False


def _parsear_fecha(valor: Optional[str]) -> Tuple[Optional[date], Optional[str]]:
    #Parsea una fecha en formato YYYY-MM-DD
    if not valor:
        return None, "La fecha es requerida."
    try:
        return date.fromisoformat(str(valor)), None
    except (ValueError, TypeError):
        return None, "Formato de fecha inválido. Utilice YYYY-MM-DD."


def validar_filtros_autorizacion(args: Any) -> Tuple[Dict[str, Any], Dict[str, str]]:
    #Valida los datos para el listado de autorizaciones
    filtros: Dict[str, Any] = {}
    errores: Dict[str, str] = {}

    for campo in ("fecha_desde", "fecha_hasta"):
        valor = args.get(campo)
        if valor:
            fecha_obj, err = _parsear_fecha(valor)
            if err:
                errores[campo] = err
            else:
                filtros[campo] = fecha_obj
    #valida que fecha_desde no sea mayor a fecha_hasta
    if "fecha_desde" in filtros and "fecha_hasta" in filtros:
        if filtros["fecha_desde"] > filtros["fecha_hasta"]:
            errores["fecha_desde"] = "fecha_desde no puede ser posterior a fecha_hasta."
    #valida que el sector sea un entero positivo
    sector = args.get("sector_id") or args.get("sector")
    if sector:
        if _es_entero_positivo(sector):
            filtros["sector_id"] = int(sector)
        else:
            errores["sector_id"] = "El sector debe ser un ID numérico entero positivo."
    #valida que el tipo de comida sea uno de los valores válidos
    comida = args.get("tipo_comida")
    if comida:
        comida_lower = comida.lower()
        if comida_lower in COMIDAS_VALIDAS:
            filtros["tipo_comida"] = TipoComidaEnum(comida_lower)
        else:
            errores["tipo_comida"] = f"Valores válidos: {list(COMIDAS_VALIDAS)}."

    menu = args.get("tipo_menu_id") or args.get("tipo_menu")
    if menu:
        if _es_entero_positivo(menu):
            filtros["tipo_menu_id"] = int(menu)
        else:
            errores["tipo_menu_id"] = "Debe ser un ID entero positivo."

    estado = args.get("estado")
    if estado:
        estado_lower = estado.lower()
        if estado_lower in {e.value for e in EstadoPedidoEnum}:
            filtros["estado"] = EstadoPedidoEnum(estado_lower)
        else:
            errores["estado"] = f"Valores válidos: {[e.value for e in EstadoPedidoEnum]}."
        #se valida segun la configuracion general
        valor = args.get("page")
        if valor is None:
            filtros["page"] = 1
        elif _es_entero_positivo(valor):
            filtros["page"] = int(valor)
        else:
            errores["page"] = "Debe ser un entero positivo."

        # El tamaño de página lo define el ajuste del sistema, no el cliente
        filtros["per_page"] = AjusteService.items_por_pagina()

    return filtros, errores


def validar_payload_autorizacion(data: Optional[Dict[str, Any]]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    #Valida el listado de resoluciones nominadas "detalle_id": 1, "autorizado": true )
    if not isinstance(data, dict):
        return {}, {"body": "El cuerpo debe ser un objeto JSON válido."}

    detalles = data.get("detalles") or data.get("autorizaciones")
    if not isinstance(detalles, list) or len(detalles) == 0:
        return {}, {"detalles": "Debe enviar un listado 'detalles' con al menos una solicitud."}

    decisiones: Dict[int, bool] = {}
    for item in detalles:
        if not isinstance(item, dict):
            return {}, {"detalles": "Cada elemento debe ser un objeto con 'detalle_id' y 'autorizado'."}

        d_id = item.get("detalle_id") or item.get("id")
        autorizado = item.get("autorizado")

        if not _es_entero_positivo(d_id) or not isinstance(autorizado, bool):
            return {}, {"detalles": "Cada item debe tener 'detalle_id' (entero) y 'autorizado' (booleano true/false)."}

        decisiones[int(d_id)] = autorizado

    return {"decisiones": decisiones}, {}


def validar_payload_rechazo(data: Optional[Dict[str, Any]]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    #Valida el cuerpo opcional para rechazar un pedido (motivo).
    motivo = None
    if isinstance(data, dict):
        motivo = data.get("motivo") or data.get("motivo_rechazo")
        if motivo is not None:
            motivo = str(motivo).strip()
    return {"motivo": motivo}, {}