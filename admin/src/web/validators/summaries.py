"""Validaciones del lado del servidor para los endpoints de resúmenes."""
from datetime import date

from src.web.validators.authorized_meals import validar_fecha
from src.web.validators.deliveries import _entero_positivo, _filtros_comunes

AGRUPAMIENTOS = ["dia", "semana", "mes", "sector", "comida", "menu"]
MAX_DIAS_RANGO = 366


def validar_filtros_resumen(args):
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

    desde, error = validar_fecha(args.get("fecha_desde"), por_defecto=date.today())
    if error:
        errores["fecha_desde"] = error
    hasta, error = validar_fecha(args.get("fecha_hasta"), por_defecto=desde)
    if error:
        errores["fecha_hasta"] = error

    if desde and hasta:
        if hasta < desde:
            errores["fecha_hasta"] = "La fecha hasta no puede ser anterior a la fecha desde."
        elif (hasta - desde).days > MAX_DIAS_RANGO:
            errores["fecha_hasta"] = f"El rango no puede superar los {MAX_DIAS_RANGO} días."
        else:
            filtros["fecha_desde"] = desde
            filtros["fecha_hasta"] = hasta

    _filtros_comunes(args, filtros, errores)  # sector_id y tipo_comida

    tipo_menu_id = (args.get("tipo_menu_id") or "").strip()
    if tipo_menu_id:
        valor = _entero_positivo(tipo_menu_id)
        if valor:
            filtros["tipo_menu_id"] = valor
        else:
            errores["tipo_menu_id"] = "El tipo de menú debe ser un número entero positivo."

    agrupar_por = (args.get("agrupar_por") or "dia").strip().lower()
    if agrupar_por in AGRUPAMIENTOS:
        filtros["agrupar_por"] = agrupar_por
    else:
        errores["agrupar_por"] = (
            f"Agrupamiento inválido. Valores permitidos: {', '.join(AGRUPAMIENTOS)}."
        )

    return filtros, errores
