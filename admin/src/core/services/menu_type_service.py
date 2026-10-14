"""Servicio de tipos de menú."""
import math
import re

from sqlalchemy import func

from src.core.database import db
from src.core.models.TipoMenu import TipoMenu
from src.core.models.DetallePedido import DetallePedido
from src.core.models.ConfiguracionSistema import ConfiguracionSistema

# Solo letras y espacios, entre 2 y 50 caracteres (valida formato y longitud juntos)
NOMBRE_REGEX = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ ]{2,50}$")


def validar_nombre(nombre, excluir_id=None):
    """Devuelve un mensaje de error, o None si el nombre es válido."""
    if not NOMBRE_REGEX.match(nombre):
        return "El nombre es obligatorio y debe tener entre 2 y 50 letras (solo letras y espacios)."

    query = db.session.query(TipoMenu).filter(
        func.lower(TipoMenu.nombre) == nombre.lower()
    )
    if excluir_id:
        query = query.filter(TipoMenu.id != excluir_id)
    if query.first():
        return "Ya existe un tipo de menú con ese nombre."
    return None


def listar_tipos_menu(pagina=1, nombre="", ordenar="nombre", direccion="asc"):
    """Retorna tipos de menú paginados, filtrados y ordenados."""
    query = db.session.query(TipoMenu)

    if nombre:
        query = query.filter(TipoMenu.nombre.ilike(f"%{nombre}%"))

    campo = TipoMenu.fecha_creacion if ordenar == "fecha_creacion" else TipoMenu.nombre
    query = query.order_by(campo.desc() if direccion == "desc" else campo.asc())

    config = db.session.query(ConfiguracionSistema).first()
    por_pagina = min(config.elementos_por_pagina if config else 25, 25)

    total_items = query.count()
    total_paginas = math.ceil(total_items / por_pagina) or 1
    pagina = max(1, min(pagina, total_paginas))

    items = query.offset((pagina - 1) * por_pagina).limit(por_pagina).all()

    return {
        "items": items,
        "pagina": pagina,
        "por_pagina": por_pagina,
        "total_items": total_items,
        "total_paginas": total_paginas,
        "tiene_ant": pagina > 1,
        "tiene_sig": pagina < total_paginas,
    }


def obtener_tipo_menu_por_id(tipo_id):
    """Devuelve un tipo de menú por id, o None."""
    return db.session.get(TipoMenu, tipo_id)


def crear_tipo_menu(nombre):
    """Crea y persiste un tipo de menú."""
    tipo = TipoMenu(nombre=nombre)
    db.session.add(tipo)
    db.session.commit()
    return tipo


def actualizar_tipo_menu(tipo, nombre):
    """Actualiza el nombre de un tipo de menú."""
    tipo.nombre = nombre
    db.session.commit()
    return tipo


def eliminar_tipo_menu(tipo_id):
    """Elimina un tipo de menú si no tiene personal ni pedidos asociados.

    Devuelve (exito, mensaje).
    """
    tipo = db.session.get(TipoMenu, tipo_id)
    if not tipo:
        return False, "El tipo de menú no existe."

    en_pedidos = (
        db.session.query(DetallePedido.id)
        .filter(DetallePedido.tipo_menu_id == tipo_id)
        .first()
    )
    if tipo.personal or en_pedidos:
        return False, (
            "No se puede eliminar: el tipo de menú está asignado a personal "
            "o figura en pedidos registrados."
        )

    nombre = tipo.nombre
    db.session.delete(tipo)
    db.session.commit()
    return True, f"Tipo de menú '{nombre}' eliminado exitosamente."