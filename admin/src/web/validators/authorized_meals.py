"""Validaciones del lado del servidor para la consulta de comidas autorizadas."""
import re
from datetime import date, datetime

from src.core.models.DetallePedido import TipoComidaEnum

PATRON_DNI = re.compile(r"^\d{7,8}$")
PATRON_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' ]{1,100}$")
TIPOS_COMIDA = [tipo.value for tipo in TipoComidaEnum]

FORMATOS = ["json", "csv"]
MAX_DIAS_RANGO = 366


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


def validar_filtros(args, exportar=False):
    """
    Valida los filtros de búsqueda de comidas autorizadas.

    - JSON (exportar=False): `fecha` (por defecto hoy) y `page` (por defecto 1).
    - CSV (exportar=True): rango fecha_desde / fecha_hasta obligatorio, sin paginación.
    - En ambos: dni, nombre, sector_id y tipo_comida opcionales y combinables.

    Returns:
        Tupla (filtros, errores).
    """
    filtros = {}
    errores = {}

    if exportar:
        desde, hasta = validar_rango(args, errores, obligatorio=True)
    else:
        desde, error = validar_fecha(args.get("fecha"), por_defecto=date.today())
        hasta = desde
        if error:
            errores["fecha"] = error

        pagina = (args.get("page") or "1").strip()
        if pagina.isdigit() and int(pagina) > 0:
            filtros["page"] = int(pagina)
        else:
            errores["page"] = "La página debe ser un número entero positivo."

    if desde and hasta:
        filtros["fecha_desde"] = desde
        filtros["fecha_hasta"] = hasta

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

    return filtros, errores


def validar_fecha_persona(args):
    """
    Valida el parámetro `fecha` del endpoint por persona (por defecto, hoy).

    Returns:
        Tupla (fecha, errores).
    """
    fecha, error = validar_fecha(args.get("fecha"), por_defecto=date.today())
    return fecha, ({"fecha": error} if error else {})

def validar_formato(args):
    """
    Valida el parámetro opcional `formato` (json por defecto, o csv).

    Returns:
        Tupla (formato, error). Si es válido, error es None.
    """
    formato = (args.get("formato") or "json").strip().lower()
    if formato in FORMATOS:
        return formato, None
    return None, f"Formato inválido. Valores permitidos: {', '.join(FORMATOS)}."


def validar_rango(args, errores, obligatorio=False):
    """
    Valida fecha_desde y fecha_hasta; si hay errores los agrega a `errores`.

    Si `obligatorio` es False y no se envían, se usa hoy (hasta = desde).
    Si es True (exportación CSV), las dos fechas son obligatorias.

    Returns:
        Tupla (desde, hasta), o (None, None) si el rango es inválido.
    """
    if obligatorio:
        for campo in ("fecha_desde", "fecha_hasta"):
            if not (args.get(campo) or "").strip():
                errores[campo] = "El rango de fechas es obligatorio para exportar."

    if "fecha_desde" not in errores:
        desde, error = validar_fecha(args.get("fecha_desde"), por_defecto=date.today())
        if error:
            errores["fecha_desde"] = error
    if "fecha_hasta" not in errores and "fecha_desde" not in errores:
        hasta, error = validar_fecha(args.get("fecha_hasta"), por_defecto=desde)
        if error:
            errores["fecha_hasta"] = error

    if "fecha_desde" in errores or "fecha_hasta" in errores:
        return None, None
    if hasta < desde:
        errores["fecha_hasta"] = "La fecha hasta no puede ser anterior a la fecha desde."
        return None, None
    if (hasta - desde).days > MAX_DIAS_RANGO:
        errores["fecha_hasta"] = f"El rango no puede superar los {MAX_DIAS_RANGO} días."
        return None, None
    return desde, hasta

    