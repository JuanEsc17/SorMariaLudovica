"""Validaciones del lado del servidor para los endpoints de resúmenes."""
from datetime import date

from src.core.models.DetallePedido import CondicionEnum
from src.core.models.Pedido import EstadoPedidoEnum
from src.web.validators.authorized_meals import validar_rango
from src.web.validators.deliveries import entero_positivo, filtros_comunes

AGRUPAMIENTOS = ["dia", "semana", "mes", "sector", "comida", "menu", "condicion"]
MAX_DIAS_RANGO = 366

CONDICIONES = ["regular", "excepcion", "todas"]
ESTADOS_PEDIDO = [e.value for e in EstadoPedidoEnum]

def validar_filtros_resumen(args, exportar=False):
    """
    Valida los filtros comunes de los resúmenes de pedidos, autorizaciones y entregas.

    Query params (todos opcionales):
        - fecha_desde, fecha_hasta: YYYY-MM-DD (por defecto hoy; hasta = desde)
        - sector_id, tipo_comida, tipo_menu_id
        - agrupar_por: dia | semana | mes | sector | comida | menu (por defecto dia)

    Args:
        args: request.args.

    Returns:
        Tupla (filtros, errores).
    """
    filtros = {}
    errores = {}

    desde, hasta = validar_rango(args, errores, obligatorio=exportar)

    if desde and hasta:
        filtros["fecha_desde"] = desde
        filtros["fecha_hasta"] = hasta

    filtros_comunes(args, filtros, errores)  # sector_id y tipo_comida

    tipo_menu_id = (args.get("tipo_menu_id") or "").strip()
    if tipo_menu_id:
        valor = entero_positivo(tipo_menu_id)
        if valor:
            filtros["tipo_menu_id"] = valor
        else:
            errores["tipo_menu_id"] = "El tipo de menú debe ser un número entero positivo."

    condicion = (args.get("condicion") or "").strip().lower() 
    if condicion:
        if condicion not in CONDICIONES:
            errores["condicion"] = (
                f"Condición inválida. Valores permitidos: {', '.join(CONDICIONES)}."
            )
        elif condicion != "todas":  # "todas" = sin filtro
            filtros["condicion"] = CondicionEnum(condicion)

    estado = (args.get("estado") or "").strip().lower()
    if estado:
        if estado in ESTADOS_PEDIDO:
            filtros["estado"] = EstadoPedidoEnum(estado)
        else:
            errores["estado"] = (
                f"Estado inválido. Valores permitidos: {', '.join(ESTADOS_PEDIDO)}."
            )

    agrupar_por = (args.get("agrupar_por") or "dia").strip().lower()
    if agrupar_por in AGRUPAMIENTOS:
        filtros["agrupar_por"] = agrupar_por
    else:
        errores["agrupar_por"] = (
            f"Agrupamiento inválido. Valores permitidos: {', '.join(AGRUPAMIENTOS)}."
        )

    return filtros, errores
