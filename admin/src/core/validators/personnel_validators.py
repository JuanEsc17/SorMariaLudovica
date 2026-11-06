from typing import Optional, Any
from ...core.database import db
from ...core.models.Personal import Personal
from ...core.models.TipoPersonal import TipoPersonal
from ...core.models.DetallePedido import DetallePedido
from ...core.models.Entrega import Entrega
from sqlalchemy import select, exists
from flask import current_app
import re

def validate_personnel_data(data: dict, is_update: bool = False, current_id: Optional[int] = None) -> list[str]:
    """
    Valida la integridad y las reglas de negocio de los datos de un registro de personal.

    Args:
        data (dict): Diccionario con los campos del formulario o petición (dni, nombre, apellido, etc.).
        is_update (bool, optional): Indica si la validación es para una actualización. Por defecto es False.
        current_id (Optional[int], optional): ID del registro actual. Por defecto es None.

    Returns:
        list[str]: Lista de mensajes de error encontrados. Si está vacía, los datos son válidos.
    """
    errors = []

    dni = str(data.get("dni", "")).strip()
    nombre = str(data.get("nombre", "")).strip()
    apellido = str(data.get("apellido", "")).strip()
    tipo_personal_id = data.get("tipo_personal_id")
    tipo_menu_id = data.get("tipo_menu_id")
    sector_id = data.get("sector_id")

    # Patrón para permitir solo letras, acentos, eñes y espacios
    patron_letras = r"^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s'-]+$"

    if not is_update:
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

    # Validaciones de formato (corren tanto en creación como en actualización si el campo viene con datos.)
    if nombre:
        if not re.match(patron_letras, nombre):
            errors.append("El nombre solo debe contener letras.")

    if apellido:
        if not re.match(patron_letras,apellido):
            errors.append("El apellido solo debe contener letras.")

    # Validación de DNI duplicado.
    if dni:
        query = select(Personal).where(Personal.dni == dni)
        if is_update and current_id:
            query = query.where(Personal.id != current_id)
        existing = db.session.scalar(query)
        if existing: 
            errors.append(f"Ya existe una persona registrada con el DNI {dni}.")

    # Validación de sector para personal fijo.
    if tipo_personal_id:
        tipo_personal = db.session.get(TipoPersonal, tipo_personal_id)
        if tipo_personal and "fijo" in tipo_personal.nombre.lower() and not sector_id:
            errors.append("El personal de tipo 'Fijo' debe tener un sector asignado.")

    if errors:
        current_app.logger.warning(f"Validación de datos fallida para DNI '{dni}': {', '.join(errors)}")

    return errors


def check_personnel_history(personnel_id: int) -> bool:
    """Verifica si la persona posee registros históricos asociados (pedidos o entregas)."""
    has_pedidos = db.session.scalar(
        select(exists().where(DetallePedido.personal_id == personnel_id))
    )
    if has_pedidos: 
        return True

    has_entregas = db.session.scalar(
        select(exists().where(Entrega.personal_retiro_id == personnel_id))
    )
    
    return bool(has_entregas) 