from flask import Blueprint, jsonify, request
from ...core.services import personnel_services
from ...web.handlers import errors
from ...web.api.auth import obtener_usuario_desde_peticion
import logging

bp = Blueprint('personnel', __name__, url_prefix = "/api/personnel")

ROLES_PERMITIDOS = ["Servicio de Alimentacion", "Jefe de Servicio", "Sector Comedor"]

def _validar_usuario_autenticado():
    """
    Helper interno para validar el token del usuario actual y verificar permisos básicos basados en roles (RBAC).

    Args:
        Ninguno.

    Returns:
        tuple[Any, Optional[Any]]: Una tupla que contiene el objeto de usuario autenticado y un objeto de error 
                                    si la validación falla (o None si todo es correcto).
    """
    user = obtener_usuario_desde_peticion()
    if not user:
        logging.warning("API - Intento de acceso no autenticado detectado.")
        return None, errors.unauthorized()
    if not user.rol or user.rol.nombre not in ROLES_PERMITIDOS:
        user_id = getattr(user, 'email', getattr(user, 'username', 'Desconocido'))
        logging.warning(f"API - Acceso prohibido (RBAC): El usuario {user_id} con rol '{getattr(user.rol, 'nombre', 'Sin Rol')}' intentó acceder a la API de personal.")
        return None, errors.forbidden()
    return user, None


@bp.route('/', methods=["GET"])
def get_all():
    """
    Endpoint API REST para devolver el listado de personal aplicando paginación, filtros y reglas de visibilidad por rol.

    Args:
        Ninguno (utiliza request.args para extraer los filtros de consulta).

    Returns:
        Response: Objeto JSON con los ítems de personal serializados, el total de registros, página actual y elementos por página, 
                  acompañado del código de estado HTTP 200 (o error correspondiente).
    """
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    filters = request.args.to_dict()
    
    results, total = personnel_services.list_all_personnel(filters, current_user=current_user)

    page = int(filters.get("page", 1))
    per_page = min(int(filters.get("per_page", 25)), 25)

    logging.info(f"API - El usuario {user_identifier} consultó el listado de personal (Total encontrados: {total}).")

    return jsonify({
        "items": [p.to_dict() for p in results],
        "total": total,
        "page": page,
        "per_page": per_page
    }), 200


@bp.route("/<int:personnel_id>", methods=["GET"])
def get_one(personnel_id):
    """
    Endpoint API REST para obtener el detalle de un integrante del personal específico aplicando control de visibilidad.

    Args:
        personnel_id (int): ID único del registro de personal solicitado.

    Returns:
        Response: Objeto JSON con los datos del personal serializados (código 200), o un mensaje de error 
                  con su respectivo código HTTP (403, 404, etc.).
    """
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    persona, error = personnel_services.get_personnel_by_id(personnel_id, current_user=current_user)

    if error == "FORBIDDEN":
        logging.warning(f"API - Acceso denegado (FORBIDDEN): El usuario {user_identifier} intentó consultar el personal ID {personnel_id} fuera de su sector.")
        return errors.forbidden()
    if not persona:
        logging.warning(f"API - Recurso no encontrado: El usuario {user_identifier} consultó el personal inexistente ID {personnel_id}.")
        return jsonify({"error": "Integrante del personal no encontrado."}), 404

    logging.info(f"API - El usuario {user_identifier} consultó el detalle del personal ID {personnel_id}.")
    return jsonify(persona.to_dict()), 200


@bp.route("/types", methods=["GET"])
def get_types():
    """
    Endpoint API REST para devolver el catálogo de tipos de personal disponibles (Ej: Fijo, Residente).

    Args:
        Ninguno.

    Returns:
        Response: Objeto JSON con la lista de tipos de personal serializados y código HTTP 200.
    """
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    types = personnel_services.list_personnel_types()
    return jsonify([t.to_dict() for t in types]), 200


@bp.route("/sectors/<int:sector_id>", methods=["GET"])
def get_by_sector(sector_id):
    """
    Endpoint API REST para devolver el personal activo perteneciente a un sector específico.

    Args:
        sector_id (int): ID del sector a consultar.

    Returns:
        Response: Objeto JSON con la lista de personal activo del sector y código HTTP 200.
    """
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    personal = personnel_services.list_personnel_by_sector(sector_id)
    return jsonify([p.to_dict() for p in personal]), 200


@bp.route("/", methods=["POST"])
def create():
    """
    Endpoint API REST para registrar un nuevo integrante del personal.

    Args:
        Ninguno (utiliza request.get_json() para capturar el cuerpo de la petición en formato JSON).

    Returns:
        Response: Objeto JSON con el mensaje de éxito y los datos del personal creado (código 201), 
                  o una lista de errores de validación con código 400.
    """
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    data = request.get_json() or {}
    
    new_person, errors_list = personnel_services.create_personnel(data)

    if errors_list:
        logging.warning(f"API - Fallo en la creación de personal por {user_identifier}: {errors_list}")
        return jsonify({"errors": errors_list}), 400

    logging.info(f"API - Personal registrado exitosamente vía JSON por {user_identifier} (ID: {new_person.id}, DNI: {new_person.dni}).")
    return jsonify({
        "message": "Personal registrado con éxito.",
        "personnel": new_person.to_dict()
    }), 201


@bp.route("/<int:personnel_id>", methods=["PUT"])
def update(personnel_id):
    """
    Endpoint API REST para modificar los datos de un integrante del personal existente.

    Args:
        personnel_id (int): ID único del registro de personal a actualizar.

    Returns:
        Response: Objeto JSON con el mensaje de éxito y los datos actualizados (código 200), 
                  o el detalle de errores y código de estado correspondiente (400, 403, 404).
    """
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    data = request.get_json() or {}
    
    updated_person, error_list, status_code = personnel_services.update_personnel(personnel_id, data, current_user=current_user)

    if error_list:
        if status_code == 403:
            logging.warning(f"API - Acceso denegado (403) al intentar actualizar el personal ID {personnel_id} por {user_identifier}.")
            return errors.forbidden()
        logging.warning(f"API - Error de validación al actualizar el personal ID {personnel_id} por {user_identifier}: {error_list}")
        return jsonify({"errors": error_list}), status_code

    logging.info(f"API - Personal ID {personnel_id} actualizado exitosamente por {user_identifier}.")
    return jsonify({
        "message": "Personal actualizado con éxito.",
        "personnel": updated_person.to_dict()
    }), status_code


@bp.route("/<int:personnel_id>", methods=["DELETE"])
def delete(personnel_id):
    """
    Endpoint API REST para realizar la baja (física o lógica) de un integrante del personal.

    Args:
        personnel_id (int): ID único del registro de personal a eliminar o dar de baja.

    Returns:
        Response: Objeto JSON con el mensaje de resultado y código de estado HTTP (200, 403, 404, etc.).
    """
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    success, message, status_code = personnel_services.delete_personnel(personnel_id, current_user=current_user)

    if not success:
        if status_code == 403:
            logging.warning(f"API - Acceso denegado (403) al intentar eliminar el personal ID {personnel_id} por {user_identifier}.")
            return errors.forbidden()
        logging.warning(f"API - Fallo al eliminar el personal ID {personnel_id} por {user_identifier}: {message}")
        return jsonify({"error": message}), status_code

    logging.info(f"API - Operación de baja/eliminación completada para el personal ID {personnel_id} por {user_identifier}.")
    return jsonify({"message": message}), status_code