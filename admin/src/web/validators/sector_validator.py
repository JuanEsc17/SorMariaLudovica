"""Validador para el módulo de sectores."""
import re
import unicodedata
from typing import Optional, Tuple
from src.core.database import db
from src.core.models.Sector import Sector


def normalizar_nombre_sector(nombre: str) -> str:
    """
    Normaliza el nombre de un sector eliminando acentos,
    diacríticos, convirtiendo a minúsculas y removiendo espacios
    y caracteres no alfanuméricos para detectar duplicados por similitud o typos.

    Ejemplos:
        'Admision de camas' -> 'admisiondecamas'
        'Admisiónde camas'  -> 'admisiondecamas'
    """
    if not nombre:
        return ""
    # Descomponer caracteres unicode para separar tildes/diacríticos
    descompuesto = unicodedata.normalize("NFKD", nombre)
    # Filtrar marcas diacríticas
    sin_tildes = "".join(c for c in descompuesto if not unicodedata.combining(c))
    # Convertir a minúsculas
    en_minusculas = sin_tildes.lower()
    # Remover todo caracter que no sea alfanumérico (espacios, guiones, símbolos, etc.)
    return re.sub(r"[^a-z0-9]", "", en_minusculas)


def buscar_sector_duplicado(nombre: str, excluir_id: Optional[int] = None) -> Optional[Sector]:
    """
    Busca si ya existe en la base de datos un sector con el mismo nombre normalizado.
    Permite excluir un sector por ID (por ejemplo, el sector que se está editando).
    """
    nombre_norm = normalizar_nombre_sector(nombre)
    if not nombre_norm:
        return None

    query = db.session.query(Sector)
    if excluir_id is not None:
        query = query.filter(Sector.id != excluir_id)

    for sector in query.all():
        if normalizar_nombre_sector(sector.nombre) == nombre_norm:
            return sector
    return None


def verificar_nombre_duplicado(nombre: str, excluir_id: Optional[int] = None) -> bool:
    """Retorna True si existe otro sector con el mismo nombre normalizado."""
    return buscar_sector_duplicado(nombre, excluir_id=excluir_id) is not None


def validar_edicion_sector(sector: Sector, nombre: str, activo: bool) -> Tuple[bool, Optional[str]]:
    """
    Valida las reglas de negocio al editar un sector:
    1. El nombre es obligatorio.
    2. No debe haber duplicidad de nombres (parseando y normalizando el input).
    3. No se puede desactivar un sector con usuarios activos asignados.

    Retorna:
        (es_valido, mensaje_error)
    """
    if not nombre:
        return False, "El nombre es obligatorio."

    if verificar_nombre_duplicado(nombre, excluir_id=sector.id):
        return False, "Ya existe otro sector con ese nombre."

    if not activo and any(u.activo for u in sector.usuarios):
        return False, "No se puede desactivar el sector porque tiene usuarios activos asignados."

    return True, None


def validar_creacion_sector(nombre: str) -> Tuple[bool, Optional[str]]:
    """
    Valida las reglas de negocio al crear un sector:
    1. El nombre es obligatorio.
    2. No debe haber duplicidad de nombres (parseando y normalizando el input).

    Retorna:
        (es_valido, mensaje_error)
    """
    if not nombre:
        return False, "El nombre es obligatorio"

    if verificar_nombre_duplicado(nombre):
        return False, "Ya existe otro sector con ese nombre"

    return True, None

