"""Validaciones del lado del servidor para los endpoints de entregas."""
import re
from datetime import date

from src.core.models.DetallePedido import TipoComidaEnum
from src.web.validators.authorized_meals import TIPOS_COMIDA, validar_fecha


def entero_positivo(valor):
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


def filtros_comunes(args, filtros, errores):
    """Valida los filtros opcionales sector_id y tipo_comida de un query string."""
    sector_id = (args.get("sector_id") or "").strip()
    if sector_id:
        valor = entero_positivo(sector_id)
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


def _validar_tercero(valor, errores):
    """Valida el tercero que retira (dni, nombre, apellido).
     Devuelve el dict limpio o None."""
    if not isinstance(valor, dict):
        errores["responsable_tercero"] = ("El tercero debe ser un objeto con "
                                         "dni, nombre y apellido.")
        return None
    dni = str(valor.get("dni") or "").strip()
    nombre = str(valor.get("nombre") or "").strip()
    apellido = str(valor.get("apellido") or "").strip()
    if not re.fullmatch(r"[0-9]{7,8}", dni):
        errores["responsable_tercero"] = "El DNI del tercero debe tener 7 u 8 dígitos numéricos."
        return None
    patron_nombre = r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' ]{2,100}"
    if not re.fullmatch(patron_nombre, nombre) or not re.fullmatch(patron_nombre, apellido):
        errores["responsable_tercero"] = ("El nombre y el apellido del tercero deben tener "
                                          "entre 2 y 100 letras.")
        return None
    return {"dni": dni, "nombre": nombre, "apellido": apellido}


def validar_nueva_entrega(datos):
    """
    Valida el cuerpo JSON para registrar una entrega.

    Formato esperado:
        {"tipo_comida": "almuerzo", "personas": [1, 2], "responsable_id": 1}
        {"tipo_comida": "almuerzo", "personas": [1, 2],
         "responsable_tercero": {"dni": "30111222", "nombre": "Ana", "apellido":
         "Pérez"}}

    El responsable es obligatorio si hay más de una persona; con una sola,
    es esa persona.
    responsable_id debe ser una de las personas incluidas.
    El tipo de menú NO se recibe (se toma de la solicitud autorizada);
    si viene, se ignora.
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
    personas = datos.get("personas")
    if not isinstance(personas, list) or not personas:
        errores["personas"] = "Debe enviar una lista con al menos una persona (ids de personal)."
    else:
        ids = [entero_positivo(p) for p in personas]
        if None in ids:
            errores["personas"] = "Cada persona debe ser un id entero positivo."
        elif len(set(ids)) != len(ids):
            errores["personas"] = "Hay personas repetidas en la lista."
        else:
            limpios["personas"] = ids

    responsable_crudo = datos.get("responsable_id")
    tercero_crudo = datos.get("responsable_tercero")
    if responsable_crudo is not None and tercero_crudo is not None:
        errores["responsable"] = "Envíe responsable_id o responsable_tercero, no ambos."
    elif responsable_crudo is not None:
        responsable_id = entero_positivo(responsable_crudo)
        if not responsable_id:
            errores["responsable_id"] = "El responsable debe ser un id entero positivo."
        elif "personas" in limpios and responsable_id not in limpios["personas"]:
            errores["responsable_id"] = ("El responsable debe ser una de las personas "
                                         "incluidas en el retiro.")
        else:
            limpios["responsable_id"] = responsable_id
    elif tercero_crudo is not None:
        tercero = _validar_tercero(tercero_crudo, errores)
        if tercero:
            limpios["responsable_tercero"] = tercero
    elif "personas" in limpios:
        if len(limpios["personas"]) == 1:
            limpios["responsable_id"] = limpios["personas"][0]
        else:
            errores["responsable"] = ("El responsable es obligatorio cuando el retiro "
                                      "incluye más de una persona.")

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

    filtros_comunes(args, filtros, errores)

    paginacion = {}
    pagina = (args.get("page") or "1").strip()
    paginacion["page"] = entero_positivo(pagina)
    if not paginacion["page"]:
        errores["page"] = "La página debe ser un número entero positivo."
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

    filtros_comunes(args, filtros, errores)
    return filtros, errores
