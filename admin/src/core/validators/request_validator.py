# src/core/validators/pedido_validator.py
"""Validaciones de entrada para pedidos de comidas."""
from datetime import date

from src.core.models.DetallePedido import TipoComidaEnum
from src.core.models.Pedido import EstadoPedidoEnum

MAX_PER_PAGE = 25

def _parse_fecha(valor: str):
    """Convierte 'YYYY-MM-DD' a date. Lanza ValueError si es inválida."""
    return date.fromisoformat(valor)

def validar_filtros_listado(args) -> tuple[dict, dict]:
    """Valida los query params del listado de pedidos.
    Returns:
        (filtros, errores). Si errores no está vacío, hay que responder 400.
    """
    filtros: dict = {}
    errores: dict = {}
    # Fechas
    for campo in ("fecha_desde", "fecha_hasta"):
        valor = args.get(campo)
        if valor:
            try:
                filtros[campo] = _parse_fecha(valor)
            except ValueError:
                errores[campo] = "Formato inválido, use YYYY-MM-DD."

    if "fecha_desde" in filtros and "fecha_hasta" in filtros:
        if filtros["fecha_desde"] > filtros["fecha_hasta"]:
            errores["fecha_desde"] = "No puede ser posterior a fecha_hasta."

    # Tipo de comida
    comida = args.get("tipo_comida")
    if comida:
        if comida in TipoComidaEnum.__members__:
            filtros["tipo_comida"] = TipoComidaEnum[comida]
        else:
            errores["tipo_comida"] = f"Valores válidos: {list(TipoComidaEnum.__members__)}"

    # Estado
    estado = args.get("estado")
    if estado:
        if estado in EstadoPedidoEnum.__members__:
            filtros["estado"] = EstadoPedidoEnum[estado]
        else:
            errores["estado"] = f"Valores válidos: {list(EstadoPedidoEnum.__members__)}"

    # Tipo de menú (id numérico)
    menu = args.get("tipo_menu_id")
    if menu:
        if menu.isdigit() and int(menu) > 0:
            filtros["tipo_menu_id"] = int(menu)
        else:
            errores["tipo_menu_id"] = "Debe ser un entero positivo."

    # Paginación
    for campo, default in (("page", 1), ("per_page", MAX_PER_PAGE)):
        valor = args.get(campo)
        if valor is None:
            filtros[campo] = default
        elif valor.isdigit() and int(valor) > 0:
            filtros[campo] = int(valor)
        else:
            errores[campo] = "Debe ser un entero positivo."

    filtros["per_page"] = min(filtros.get("per_page", MAX_PER_PAGE), MAX_PER_PAGE)
    return filtros, errores