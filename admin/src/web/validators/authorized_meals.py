"""Validaciones del lado del servidor para la consulta de comidas autorizadas."""
import re
from datetime import date, datetime

from src.core.models.DetallePedido import TipoComidaEnum

PATRON_DNI = re.compile(r"^\d{7,8}$")
PATRON_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' ]{1,100}$")
TIPOS_COMIDA = [tipo.value for tipo in TipoComidaEnum]


def validar_fecha(valor, por_defecto=None):
    """
    Convierte un texto con formato YYYY-MM-DD en un objeto date.

    Args:
        valor: texto recibido (puede ser None o vacío).
        por_defecto: fecha a devolver si no se envió valor.

    Returns:
        Tupla (fecha, error). Si es válida, error es None.
    """
    if valor is None or valor.strip() == "":
        return por_defecto, None
    try:
        return datetime.strptime(valor.strip(), "%Y-%m-%d").date(), None
    except ValueError:
        return None, "La fecha debe tener el formato YYYY-MM-DD."


def validar_filtros(args):
    """
    Valida los filtros de búsqueda de comidas autorizadas.

    Filtros aceptados: fecha, dni, nombre (nombre o apellido), sector_id y tipo_comida.
    Se exige al menos uno para no devolver todo el sistema de una vez.

    Args:
        args: diccionario con los parámetros de query (request.args).

    Returns:
        Tupla (filtros, errores). `filtros` contiene los valores ya convertidos
        y `errores` un diccionario campo -> mensaje (vacío si todo es válido).
    """
    filtros = {}
    errores = {}

    fecha, error = validar_fecha(args.get("fecha"))
    if error:
        errores["fecha"] = error
    elif fecha:
        filtros["fecha"] = fecha

    dni = (args.get("dni") or "").strip()
    if dni:
        if PATRON_DNI.match(dni):
            filtros["dni"] = dni
        else:
            errores["dni"] = "El DNI debe contener solo números (7 u 8 dígitos)."

    nombre = (args.get("nombre") or "").strip()
    if nombre:
        if PATRON_NOMBRE.match(nombre):
            filtros["nombre"] = nombre
        else:
            errores["nombre"] = "El nombre solo puede contener letras y espacios (máx. 100)."

    sector_id = (args.get("sector_id") or "").strip()
    if sector_id:
        if sector_id.isdigit() and int(sector_id) > 0:
            filtros["sector_id"] = int(sector_id)
        else:
            errores["sector_id"] = "El sector debe ser un número entero positivo."

    tipo_comida = (args.get("tipo_comida") or "").strip().lower()
    if tipo_comida:
        if tipo_comida in TIPOS_COMIDA:
            filtros["tipo_comida"] = TipoComidaEnum(tipo_comida)
        else:
            errores["tipo_comida"] = (
                f"Tipo de comida inválido. Valores permitidos: {', '.join(TIPOS_COMIDA)}."
            )

    if not filtros and not errores:
        errores["filtros"] = (
            "Debe enviar al menos un filtro: fecha, dni, nombre, sector_id o tipo_comida."
        )

    return filtros, errores


def validar_fecha_persona(args):
    """
    Valida el parámetro `fecha` del endpoint por persona (por defecto, hoy).

    Returns:
        Tupla (fecha, errores).
    """
    fecha, error = validar_fecha(args.get("fecha"), por_defecto=date.today())
    return fecha, ({"fecha": error} if error else {})
