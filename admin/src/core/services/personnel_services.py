from typing import List, Optional
from src.core.database import db
from src.core.models import Personal, TipoPersonal
from src.core.models.Personal import Personal

def list_all_personnel() -> List[Personal]:
    """Devuelve la lista de todo el personal activo."""
    return db.session.query(Personal).filter_by(activo=True).all()

def get_personnel_by_id(personnel_id:int) -> Optional[Personal]:
    """Öbtiene un integrante del personal por ID si está activo."""
    person = db.session.get(Personal, personnel_id)
    if person and person.activo:
        return person
    return None

def list_personnel_by_sector(sector_id: int):
    """Obtiene el personal activo de un sector específico."""
    return db.session.query(Personal).filter_by(sector_id=sector_id, activo=True).all()

def list_personnel_types():
    """Devuelve el catálogo de tipos de personal (Fijo, Residente)."""
    return db.session.query(TipoPersonal).all()

def validate_personnel_data(data: dict, is_update: bool = False, current_id: int = None) -> list:
    """Valida las reglas de negocio antes de guardar o editar."""
    errors = []

    dni = str(data.get("dni", "")).strip()
    nombre = str(data.get("nombre", "")).strip()
    apellido = str(data.get("apellido", "")).strip()
    tipo_personal_id = data.get("tipo_personal_id")
    tipo_menu_id = data.get("tipo_menu_id")
    sector_id = data.get("sector_id")

    # Chequeo de campos obligatorios
    if not dni:
        errors.append("El DNI es obligatorio.")
    elif not dni.isdigit():
        errors.append("El DNI debe contener únicamente números.")

    if not nombre:
        errors.append("El nombre es obligatorio.")

    if not apellido:
        errors.append("El apellido es obligatorio.")

    if not tipo_personal_id:
        errors.append("Debe seleccionar un tipo de personal.")

    if not tipo_menu_id:
        errors.append("Debe seleccionar un tipo de menú por defecto.")

    # Chequeo de DNI Único
    if dni:
        existing = db.session.query(Personal).filter_by(dni=dni).first()
        if existing:
            if not is_update or (is_update and existing.id != current_id):
                errors.append("Ya existe un integrante del personal registrado con ese DNI.")

    # Regla de negocio: Personal 'Fijo' requiere Sector obligatoriamente
    if tipo_personal_id:
        tipo_personal = db.session.get(TipoPersonal, tipo_personal_id)
        if tipo_personal and "fijo" in tipo_personal.nombre.lower() and not sector_id:
            errors.append("El personal de tipo 'Fijo' debe tener un sector asignado.")

    return errors

def create_personnel(data: dict):
    """Crea un nuevo registro de personal tras validar datos."""
    errors = validate_personnel_data(data)
    if errors:
        return None, errors

    new_person = Personal(
        dni=str(data.get("dni")).strip(),
        nombre=str(data.get("nombre")).strip(),
        apellido=str(data.get("apellido")).strip(),
        tipo_personal_data=data.get("tipo_personal_id"),
        tipo_menu_id=data.get("tiop_menu_id"),
        sector_id=data.get("sector_id"),
        activo=True
    )

    db.session.add(new_person)
    db.session.commit()
    return new_person, [] # Para consistencia en la firma del retorno (siempre una tupla con dos elementos).

def update_personnel(personnel_id: int, data: dict):
    """Modifica un registro de personal, tras validar sus reglas de negocio."""
    persona = get_personnel_by_id(personnel_id)
    if not persona:
        return None, ["Integrante del personal no encontrado."]

    errors = validate_personnel_data(data, is_update=True, current_id=personnel_id)
    if errors:
        return None, errors

    # Proximamente logica de actualizacion de campos y manejo de tipos.

    return persona, []


def delete_personnel(personnel_id: int) -> bool:
    """Aplica baja lógica (activo = False) a un integrante."""
    person = get_personnel_by_id(personnel_id)
    if not person:
        return False

    person.activo = False
    db.session.commit()
    return True