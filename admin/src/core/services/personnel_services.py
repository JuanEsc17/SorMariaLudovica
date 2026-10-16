from typing import List, Optional, Any
from ...core.database import db
from ...core.models.Personal import Personal
from ...core.models.TipoPersonal import TipoPersonal
from ...core.models.DetallePedido import DetallePedido
from ...core.models.Entrega import Entrega
from ...core.models.Sector import Sector
from sqlalchemy import or_, select, exists, desc, asc
from flask import current_app

def list_all_personnel(filters: dict[str, Any], current_user: Any = None) -> tuple[List[Personal], int]:
    """
    Busca y lista personal aplicando filtros, ordenamiento por columnas, paginación y restricciones por rol.

    Args:
        filters (dict[str, Any]): Diccionario de filtros que puede contener 'q', 'sector_id', 
                                    'tipo_personal_id', 'activo', 'page', 'per_page', 'sort_by' y 'order'.
        current_user (Any, optional): Usuario actual de la sesión para aplicar restricciones de visibilidad. 
                                     Por defecto es None.

    Returns:
        tuple[List[Personal], int]: Una tupla que contiene la lista de objetos Personal para la página 
                                    actual y el número total de registros coincidentes.
    """
    query = select(Personal)

    # Aplico restricciones de visibilidad por Rol (Jefe de Servicio).
    if current_user and current_user.rol.nombre == "Jefe de Servicio":
        user_sector_id = getattr(current_user, "sector_id", None)
        current_app.logger.info(f"Aplicando restricciones de visibilidad para el Jefe de Servicio en sector ID {user_sector_id}.")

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
        query = query.where(Personal.tipo_personal_id == filters["tipo_personal_id"])

    # Estado: Por defecto solo personas activas.
    activo = str(filters.get("activo", "true")).lower() == "true"
    query = query.where(Personal.activo == activo)

    # Ordenamiento por columnas
    sort_by = filters.get("sort_by", "apellido")
    order = filters.get("order", "asc")

    column_mapping = {
        "apellido": Personal.apellido,
        "nombre": Personal.nombre,
        "dni": Personal.dni,
        "created_at": Personal.id  # O la columna de fecha si la tienes mapeada
    }

    sort_column = column_mapping.get(sort_by, Personal.apellido)
    if order == "desc":
        query = query.order_by(desc(sort_column))
    else:
        query = query.order_by(asc(sort_column))

    # Paginación dinámica
    page = int(filters.get("page", 1))
    per_page = int(filters.get("per_page", 25))

    total = len(db.session.scalars(query).all())
    paginated_query = query.offset((page - 1) * per_page).limit(per_page)
    results = db.session.scalars(paginated_query).all()

    return list(results), total


def get_personnel_by_id(personnel_id: int, current_user: Any = None) -> tuple[Optional[Personal], Optional[str]]:
    """
    Obtiene un registro de personal por su ID validando permisos de visibilidad si es Jefe de Servicio.

    Args:
        personnel_id (int): ID único del registro de personal a buscar.
        current_user (Any, optional): Usuario actual de la sesión para validar restricciones de acceso. 
                                     Por defecto es None.

    Returns:
        tuple[Optional[Personal], Optional[str]]: Una tupla con el objeto Personal (o None si no existe/sin acceso) 
                                                 y un mensaje de error o código de estado (ej: "FORBIDDEN") si aplica.
    """
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    persona = db.session.get(Personal, personnel_id)
    
    if not persona:
        current_app.logger.warning(f"Recurso no encontrado: El usuario {user_identifier} intentó consultar un personal inexistente (ID {personnel_id}).")
        return None, "Persona no encontrada."

    if current_user and current_user.rol.nombre == "Jefe de Servicio":
        user_sector_id = getattr(current_user, "sector_id", None)
        is_residente = persona.tipo_personal.nombre == "Residente" if persona.tipo_personal else False

        if persona.sector_id != user_sector_id and not is_residente:
            current_app.logger.warning(f"Acceso denegado (FORBIDDEN): El usuario {user_identifier} intentó acceder al personal ID {personnel_id} fuera de su sector autorizado.")
            return None, "FORBIDDEN" 
        
    return persona, None


def list_personnel_by_sector(sector_id: int, current_user: Any = None) -> tuple[Optional[List[Personal]], Optional[str], int]:
    """
    Obtiene la lista completa de personal activo perteneciente a un sector específico, 
    validando existencia y restricciones de permisos según el rol del usuario.

    Args:
        sector_id (int): ID del sector a consultar.
        current_user (Any, optional): Usuario actual de la sesión para validar restricciones de visibilidad. 
                                     Por defecto es None.

    Returns:
        tuple[Optional[List[Personal]], Optional[str], int]: Una tupla con la lista de objetos Personal 
                                                            activos, un mensaje de error (si aplica) y el 
                                                            código de estado HTTP (200, 403, 404).
    """
    sector = db.session.get(Sector, sector_id)
    if not sector:
        return None, "Sector no encontrado", 404

    if current_user and current_user.rol.nombre == "Jefe de Servicio":
        user_sector_id = getattr(current_user, "sector_id", None)
        if user_sector_id != sector_id:
            current_app.logger.warning(f"Acceso denegado: Jefe de Servicio intentó consultar personal del sector {sector_id} ajeno al suyo ({user_sector_id}).")
            return None, "No tiene permisos para ver personal de este sector", 403

    query = select(Personal).where(Personal.sector_id == sector_id, Personal.activo == True)
    personal = db.session.scalars(query).all()
    
    return list(personal), None, 200


def list_personnel_types() -> List[TipoPersonal]:
    """
    Devuelve el catálogo completo de los tipos de personal disponibles (Ej: Fijo, Residente).

    Returns:
        List[TipoPersonal]: Lista con todos los tipos de personal registrados en el sistema.
    """
    return db.session.query(TipoPersonal).all()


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

    if dni:
        query = select(Personal).where(Personal.dni == dni)
        if is_update and current_id:
            query = query.where(Personal.id != current_id)
        existing = db.session.scalar(query)
        if existing: 
            errors.append(f"Ya existe una persona registrada con el DNI {dni}.")

    if tipo_personal_id:
        tipo_personal = db.session.get(TipoPersonal, tipo_personal_id)
        if tipo_personal and "fijo" in tipo_personal.nombre.lower() and not sector_id:
            errors.append("El personal de tipo 'Fijo' debe tener un sector asignado.")

    if errors:
        current_app.logger.warning(f"Validación de datos fallida para DNI '{dni}': {', '.join(errors)}")

    return errors


def create_personnel(data: dict) -> tuple[Optional[Personal], list[str], int]:
    """
    Crea un nuevo registro de personal en la base de datos tras validar sus datos.

    Args:
        data (dict): Diccionario con los datos del nuevo personal.

    Returns:
        tuple[Optional[Personal], list[str], int]: Objeto Personal creado, lista de errores y código HTTP (201, 400, 409).
    """
    errors = validate_personnel_data(data)
    if errors:
        status_code = 409 if any("Ya existe una persona registrada con el DNI" in err for err in errors) else 400
        return None, errors, status_code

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
    
    current_app.logger.info(f"Nuevo personal creado exitosamente: ID {new_person.id} (DNI: {new_person.dni}).")
    return new_person, [], 201


def update_personnel(personnel_id: int, data: dict, current_user: Any = None) -> tuple[Optional[Personal], list[str], int]:
    """
    Modifica los datos de un integrante del personal aplicando reglas de transición y permisos por rol.

    Args:
        personnel_id (int): ID del registro a modificar.
        data (dict): Diccionario con los nuevos datos a actualizar.
        current_user (Any, optional): Usuario actual de la sesión.

    Returns:
        tuple[Optional[Personal], list[str], int]: Objeto actualizado, lista de errores y código HTTP.
    """
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    persona, error = get_personnel_by_id(personnel_id, current_user)

    if error == "FORBIDDEN":
        current_app.logger.warning(f"Acceso denegado (FORBIDDEN): El usuario {user_identifier} intentó modificar el registro de personal ID {personnel_id}.")
        return None, ["No tiene permisos para modificar este integrante del personal."], 403
    if not persona:
        return None, ["Integrante del personal no encontrado."], 404

    if current_user and current_user.rol.nombre == "Jefe de Servicio":
        if persona.tipo_personal and persona.tipo_personal.nombre == "Residente":
            current_app.logger.warning(f"Seguridad violada: El Jefe de Servicio {user_identifier} intentó modificar al residente ID {personnel_id}.")
            return None, ["El Jefe de Servicio no puede modificar Residentes."], 403

    errors = validate_personnel_data(data, is_update=True, current_id=personnel_id)
    if errors:
        status_code = 409 if any("Ya existe una persona registrada con el DNI" in err for err in errors) else 400
        return None, errors, status_code

    nuevo_tipo_id = data.get("tipo_personal_id", persona.tipo_personal_id)
    nuevo_tipo = db.session.get(TipoPersonal, nuevo_tipo_id) if nuevo_tipo_id else None

    if nuevo_tipo:
        if nuevo_tipo.nombre == "Residente":
            persona.sector_id = None
        elif "fijo" in nuevo_tipo.nombre.lower():
            target_sector = data.get("sector_id", persona.sector_id)
            if not target_sector:
                return None, ["Para Personal Fijo debe indicarse obligatoriamente el sector."], 400
            persona.sector_id = target_sector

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
    current_app.logger.info(f"Personal actualizado exitosamente: ID {personnel_id} por el usuario {user_identifier}.")

    return persona, [], 200


def _check_personnel_history(personnel_id: int) -> bool:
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


def delete_personnel(personnel_id: int, current_user: Any = None) -> tuple[bool, str, int]:
    """
    Aplica baja física o lógica validando permisos de visibilidad y restricciones de rol.

    Args:
        personnel_id (int): ID del registro.
        current_user (Any, optional): Usuario actual.

    Returns:
        tuple[bool, str, int]: Éxito, mensaje y código HTTP.
    """
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    
    persona, error = get_personnel_by_id(personnel_id, current_user)
    if error == "FORBIDDEN":
        current_app.logger.warning(f"Acceso denegado (FORBIDDEN): El usuario {user_identifier} intentó eliminar al personal ID {personnel_id}.")
        return False, "Un Jefe de Servicio solo puede operar sobre su propio sector.", 403
    if not persona:
        current_app.logger.warning(f"Recurso no encontrado: El usuario {user_identifier} intentó eliminar un registro inexistente (ID {personnel_id}).")
        return False, "Persona no encontrada.", 404

    if current_user and current_user.rol.nombre == "Jefe de Servicio":
        if persona.tipo_personal and persona.tipo_personal.nombre == "Residente":
            current_app.logger.warning(f"Seguridad violada: El Jefe de Servicio {user_identifier} intentó dar de baja al residente ID {personnel_id}.")
            return False, "Un Jefe de Servicio no puede dar de baja a Residentes.", 403

    try:
        has_history = _check_personnel_history(personnel_id)

        if has_history:
            persona.activo = False
            db.session.commit()
            current_app.logger.info(f"Baja lógica aplicada: El usuario {user_identifier} marcó como inactivo al personal ID {personnel_id}.")
            return True, "Persona marcada como inactiva debido a registros históricos existentes.", 200
        else:
            db.session.delete(persona)
            db.session.commit()
            current_app.logger.info(f"Baja física aplicada: El usuario {user_identifier} eliminó permanentemente al personal ID {personnel_id}.")
            return True, "Persona eliminada físicamente de la base de datos.", 200
            
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error crítico en base de datos al procesar baja del personal ID {personnel_id}: {str(e)}")
        return False, "Ocurrió un error interno en la base de datos al procesar la solicitud.", 500


def import_personnel_from_csv(csv_reader: Any, current_user: Any = None) -> tuple[int, list[str]]:
    """
    Procesa un lector CSV fila por fila de forma segura y resiliente para la importación masiva.

    Args:
        csv_reader (Any): Lector de CSV iterable.
        current_user (Any, optional): Usuario actual.

    Returns:
        tuple[int, list[str]]: Cantidad de registros exitosos y lista de errores detallados.
    """
    exitosos = 0
    errores = []
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Sistema'))

    for index, row in enumerate(csv_reader, start=1):
        try:
            data = {
                "dni": row.get("dni", "").strip(),
                "nombre": row.get("nombre", "").strip(),
                "apellido": row.get("apellido", "").strip(),
                "tipo_personal_id": int(row["tipo_personal_id"]) if row.get("tipo_personal_id") else None,
                "sector_id": int(row["sector_id"]) if row.get("sector_id") else None,
                "tipo_menu_id": int(row["tipo_menu_id"]) if row.get("tipo_menu_id") else None,
            }

            _, service_errors, status_code = create_personnel(data)

            if service_errors:
                error_msg = f"Fila {index} (DNI {data.get('dni')}): {', '.join(service_errors)}"
                errores.append(error_msg)
                current_app.logger.warning(f"Importación CSV - Error de validación: {error_msg}")
            else:
                exitosos += 1

        except (ValueError, TypeError, KeyError) as e:
            error_msg = f"Fila {index}: Error de formato en los datos provistos ({str(e)})."
            errores.append(error_msg)
            current_app.logger.warning(f"Importación CSV - Excepción controlada: {error_msg}")
        except Exception as e:
            db.session.rollback()
            error_msg = f"Fila {index}: Error inesperado al procesar el registro."
            errores.append(error_msg)
            current_app.logger.error(f"Error crítico en importación CSV fila {index}: {str(e)}")

    current_app.logger.info(f"Importación CSV finalizada por {user_identifier}. Exitosos: {exitosos}, Errores: {len(errores)}")
    return exitosos, errores