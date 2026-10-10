"""Validaciones del lado del servidor para los endpoints de entregas."""
from datetime import date

from src.core.models.DetallePedido import TipoComidaEnum
from src.web.validators.authorized_meals import TIPOS_COMIDA, validar_fecha

MAX_POR_PAGINA = 25


def _entero_positivo(valor):
    """Devuelve el valor como int si es un entero positivo; si no, None."""
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor if valor > 0 else None
    if isinstance(valor, str) and valor.strip().isdigit() and int(valor) > 0:
        return int(valor)
    return None


def _tipo_comida(valor):
    """Devuelve el TipoComidaEnum correspondiente o None si no es válido."""
    if not isinstance(valor, str):
        return None
    valor = valor.strip().lower()
    return TipoComidaEnum(valor) if valor in TIPOS_COMIDA else None


def _mensaje_tipo_comida():
    """Mensaje de error estándar para un tipo de comida inválido."""
    return f"Tipo de comida inválido. Valores permitidos: {', '.join(TIPOS_COMIDA)}."


def _filtros_comunes(args, filtros, errores):
    """Valida los filtros opcionales sector_id y tipo_comida de un query string."""
    sector_id = (args.get("sector_id") or "").strip()
    if sector_id:
        valor = _entero_positivo(sector_id)
        if valor:
            filtros["sector_id"] = valor
        else:
            errores["sector_id"] = "El sector debe ser un número entero positivo."

    tipo_comida = (args.get("tipo_comida") or "").strip()
    if tipo_comida:
        valor = _tipo_comida(tipo_comida)
        if valor:
            filtros["tipo_comida"] = valor
        else:
            errores["tipo_comida"] = _mensaje_tipo_comida()


def validar_nueva_entrega(datos):
    """
    Valida el cuerpo JSON para registrar una entrega.

    Formato esperado:
        {"tipo_comida": "almuerzo", "responsable_id": 1, "personas": [1, 2]}

    La fecha, la hora y el usuario NO se reciben: los completa el servidor.

    Args:
        datos: diccionario recibido (request.get_json()).

    Returns:
        Tupla (datos_limpios, errores).
    """
    if not isinstance(datos, dict):
        return {}, {"body": "Se esperaba un objeto JSON."}

    limpios = {}
    errores = {}

    tipo_comida = _tipo_comida(datos.get("tipo_comida"))
    if tipo_comida:
        limpios["tipo_comida"] = tipo_comida
    else:
        errores["tipo_comida"] = _mensaje_tipo_comida()

    responsable_id = _entero_positivo(datos.get("responsable_id"))
    if responsable_id:
        limpios["responsable_id"] = responsable_id
    else:
        errores["responsable_id"] = "El responsable del retiro es obligatorio (id de personal)."

    personas = datos.get("personas")
    if not isinstance(personas, list) or not personas:
        errores["personas"] = "Debe enviar una lista con al menos una persona (ids de personal)."
    else:
        ids = [_entero_positivo(p) for p in personas]
        if None in ids:
            errores["personas"] = "Cada persona debe ser un id entero positivo."
        elif len(set(ids)) != len(ids):
            errores["personas"] = "Hay personas repetidas en la lista."
        else:
            limpios["personas"] = ids

    return limpios, errores


def validar_filtros_listado(args, fecha_por_defecto=None):
    """
    Valida los filtros y la paginación del listado de entregas.

    Args:
        args: request.args.
        fecha_por_defecto: fecha a usar si no se envía (ej. hoy para Sector Comedor).

    Returns:
        Tupla (filtros, paginacion, errores).
    """
    filtros = {}
    errores = {}

    fecha, error = validar_fecha(args.get("fecha"), por_defecto=fecha_por_defecto)
    if error:
        errores["fecha"] = error
    elif fecha:
        filtros["fecha"] = fecha

    _filtros_comunes(args, filtros, errores)

    paginacion = {}
    pagina = (args.get("page") or "1").strip()
    paginacion["page"] = _entero_positivo(pagina)
    if not paginacion["page"]:
        errores["page"] = "La página debe ser un número entero positivo."

    por_pagina = (args.get("per_page") or "").strip()
    if por_pagina:
        valor = _entero_positivo(por_pagina)
        if valor and valor <= MAX_POR_PAGINA:
            paginacion["per_page"] = valor
        else:
            errores["per_page"] = f"per_page debe estar entre 1 y {MAX_POR_PAGINA}."

    return filtros, paginacion, errores


def validar_filtros_resumen(args):
    """
    Valida los filtros del resumen de entregas.

    `fecha` es opcional (por defecto hoy); `tipo_comida` y `sector_id` son opcionales.

    Returns:
        Tupla (filtros, errores).
    """
    filtros = {}
    errores = {}

    fecha, error = validar_fecha(args.get("fecha"), por_defecto=date.today())
    if error:
        errores["fecha"] = error
    else:
        filtros["fecha"] = fecha

    _filtros_comunes(args, filtros, errores)
    return filtros, errores
