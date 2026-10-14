from typing import List, Optional
from ...core.database import db
from ...core.models.Personal import Personal
from ...core.models.TipoPersonal import TipoPersonal
from ...core.models.DetallePedido import DetallePedido
from ...core.models.Entrega import Entrega
from sqlalchemy import or_, select, exists

def list_all_personnel(filters: dict[str, any], current_user: any = None) -> tuple[List[Personal], int]:
    """Busca y lista personal aplicando filtros, paginación (max 25) y restricciones por rol."""
    query = select(Personal)

    # Aplico restricciones de visibilidad por Rol (Jefe de Servicio).
    if current_user and getattr(current_user, "role", "") == "Jefe de Servicio":
        user_sector_id = getattr(current_user, "sector_id", None)

        # Ve su propio sector o personas de tipo Residente.
        query = query.join(Personal.tipo_personal).where(
            or_(
                Personal.sector_id == user_sector_id,
                TipoPersonal.nombre == "Residente"
            )
        )

    # Filtros dinámicos de búsqueda.
    if filters.get("q"):
        termino = f"%{filters['q']}%"
        query = query.where(
            or_(
                Personal.dni.ilike(termino),
                Personal.nombre.ilike(termino),
                Personal.apellido.ilike(termino)
            )
        )

    if filters.get("sector_id"):
        query = query.where(Personal.sector_id == filters["sector_id"])
    if filters.get("tipo_personal_id"):
        # Corregido typo: tipo_perosnal_id -> tipo_personal_id
        query = query.where(Personal.tipo_personal_id == filters["tipo_personal_id"])

    # Estado: Por defecto solo personas activas.
    activo = str(filters.get("activo", "true")).lower() == "true"
    query = query.where(Personal.activo == activo)

    # Paginación (Máximo 25 por página).
    page = int(filters.get("page", 1))
    per_page = min(int(filters.get("per_page", 25)), 25)

    total = len(db.session.scalars(query).all())
    paginated_query = query.offset((page - 1) * per_page).limit(per_page)
    results = db.session.scalars(paginated_query).all()

    return list(results), total


def get_personnel_by_id(personnel_id: int, current_user: any = None) -> tuple[Optional[Personal], Optional[str]]:
    """Obtiene una persona validando permisos de visibilidad si es Jefe de Servicio."""
    persona = db.session.get(Personal, personnel_id)
    if not persona:
        return None, "Persona no encontrada."

    if current_user and getattr(current_user, "role", "") == "Jefe de Servicio":
        user_sector_id = getattr(current_user, "sector_id", None)
        is_residente = persona.tipo_personal.nombre == "Residente" if persona.tipo_personal else False

        if persona.sector_id != user_sector_id and not is_residente:
            return None, "FORBIDDEN"  # Se traducirá a HTTP 403
        
    return persona, None


def list_personnel_by_sector(sector_id: int):
    """Obtiene el personal activo de un sector específico."""
    return db.session.query(Personal).filter_by(sector_id=sector_id, activo=True).all()


def list_personnel_types():
    """Devuelve el catálogo de tipos de personal (Fijo, Residente)."""
    return db.session.query(TipoPersonal).all()


def validate_personnel_data(data: dict, is_update: bool = False, current_id: Optional[int] = None) -> list:
    """Valida la integridad de los datos de personal."""
    errors = []

    dni = str(data.get("dni", "")).strip()
    nombre = str(data.get("nombre", "")).strip()
    apellido = str(data.get("apellido", "")).strip()
    tipo_personal_id = data.get("tipo_personal_id")
    tipo_menu_id = data.get("tipo_menu_id")
    sector_id = data.get("sector_id")

    # Chequeo de campos obligatorios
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

    # Chequeo de DNI Único
    if dni:
        query = select(Personal).where(Personal.dni == dni)
        if is_update and current_id:
            query = query.where(Personal.id != current_id)
        existing = db.session.scalar(query)
        if existing: 
            errors.append(f"Ya existe una persona registrada con el DNI {dni}.")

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

    # Corregidos atributos del constructor y typo tiop_menu_id -> tipo_menu_id
    new_person = Personal(
        dni=str(data.get("dni")).strip(),
        nombre=str(data.get("nombre")).strip(),
        apellido=str(data.get("apellido")).strip(),
        tipo_personal_id=data.get("tipo_personal_id"),
        tipo_menu_id=data.get("tipo_menu_id"),
        sector_id=data.get("sector_id"),
        activo=True
    )

    db.session.add(new_person)
    db.session.commit()
    return new_person, []


def update_personnel(personnel_id: int, data: dict, current_user: any = None) -> tuple[Optional[Personal], list[str], int]:
    """Modifica datos aplicando reglas de transición entre Fijo/Residente."""
    persona, error = get_personnel_by_id(personnel_id, current_user)

    if error == "FORBIDDEN":
        return None, ["No tiene permisos para modificar este integrante del personal."], 403
    if not persona:
        return None, ["Integrante del personal no encontrado."], 404

    # Control adicional de rol específico para PUT (Jefe de Servicio no puede editar Residentes)
    if current_user and getattr(current_user, "role", "") == "Jefe de Servicio":
        if persona.tipo_personal and persona.tipo_personal.nombre == "Residente":
            return None, ["El Jefe de Servicio no puede modificar Residentes."], 403

    # Valido los datos enviados en el JSON
    errors = validate_personnel_data(data, is_update=True, current_id=personnel_id)
    if errors:
        return None, errors, 400

    # Transición de Tipos (Personal Fijo <-> Residente)
    nuevo_tipo_id = data.get("tipo_personal_id", persona.tipo_personal_id)
    nuevo_tipo = db.session.get(TipoPersonal, nuevo_tipo_id) if nuevo_tipo_id else None

    if nuevo_tipo:
        if nuevo_tipo.nombre == "Residente":
            persona.sector_id = None
        elif nuevo_tipo.nombre == "Personal Fijo":
            target_sector = data.get("sector_id", persona.sector_id)
            if not target_sector:
                return None, ["Para Personal Fijo debe indicarse obligatoriamente el sector."], 400
            persona.sector_id = target_sector

    # Actualización de Campos
    if "nombre" in data:
        persona.nombre = data["nombre"].strip()
    if "apellido" in data:
        persona.apellido = data["apellido"].strip()
    if "dni" in data:
        persona.dni = str(data["dni"]).strip()
    if "tipo_menu_id" in data:
        persona.tipo_menu_id = data["tipo_menu_id"]

    persona.tipo_personal_id = nuevo_tipo_id

    db.session.commit()

    return persona, [], 200


def _check_personnel_history(personnel_id: int) -> bool:
    """
    Verifica en la BD si la persona tiene registros asociados en detalles de pedidos 
    o entregas antes de permitir su eliminación física.
    """
    has_pedidos = db.session.scalar(
        select(exists().where(DetallePedido.personal_id == personnel_id))
    )
    if has_pedidos: 
        return True

    has_entregas = db.session.scalar(
        select(exists().where(Entrega.personal_retiro_id == personnel_id))
    )
    
    return bool(has_entregas) 


def delete_personnel(personnel_id: int, current_user: any = None) -> tuple[bool, str, int]:
    """Aplica baja física si no tiene historial asociado, o baja lógica si posee registros,
    reutilizando get_personnel_by_id para la búsqueda y permisos de visibilidad."""
    
    persona, error = get_personnel_by_id(personnel_id, current_user)
    if error == "FORBIDDEN":
        return False, "Un Jefe de Servicio solo puede operar sobre su propio sector.", 403
    if not persona:
        return False, "Persona no encontrada.", 404

    # Control adicional de rol específico para DELETE (Jefe de Servicio no puede dar de baja Residentes)
    if current_user and getattr(current_user, "role", "") == "Jefe de Servicio":
        if persona.tipo_personal and persona.tipo_personal.nombre == "Residente":
            return False, "Un Jefe de Servicio no puede dar de baja a Residentes.", 403

    has_history = _check_personnel_history(personnel_id)

    # Determino si es baja lógica o física.
    if has_history:
        persona.activo = False
        db.session.commit()
        return True, "Persona marcada como inactiva debido a registros históricos existentes.", 200
    else:
        db.session.delete(persona)
        db.session.commit()
        return True, "Persona eliminada físicamente de la base de datos.", 200


def import_personnel_from_csv(csv_reader, current_user: any = None) -> tuple[int, list[str]]:
    """Procesa un lector CSV para la carga masiva de personal."""
    exitosos = 0
    errores = []

    for index, row in enumerate(csv_reader, start=1):
        # Mapeo y limpio las columnas esperadas en el csv.
        data = {
            "dni": row.get("dni", "").strip(),
            "nombre": row.get("nombre", "").strip(),
            "apellido": row.get("apellido", "").strip(),
            "tipo_personal_id": int(row["tipo_personal_id"]) if row.get("tipo_personal_id") else None,
            "sector_id": int(row["sector_id"]) if row.get("sector_id") else None,
            "tipo_menu_id": int(row["tipo_menu_id"]) if row.get("tipo_menu_id") else None,
        }

        # Reutilizo la función create_personnel existente para aplicar las validaciones de negocio.
        _, service_errors = create_personnel(data)

        if service_errors:
            # Si hay errores de validación, los guardo detallando la fila y el DNI.
            errores.append(f"Fila {index} (DNI {data.get('dni')}): {', '.join(service_errors)}") 
        else:
            exitosos += 1

    return exitosos, errores