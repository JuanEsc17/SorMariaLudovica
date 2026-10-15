from flask import Blueprint, jsonify, request
from ...core.services import personnel_services
from ...web.decorators.auth import api_permiso_requerido, g
import logging

bp = Blueprint('personnel', __name__, url_prefix = "/api/personnel")

@bp.route('/', methods=["GET"])
@api_permiso_requerido("personnel_index")
def get_all():
    """
    Endpoint API REST para devolver el listado de personal aplicando paginación, filtros y reglas RBAC.

    Args:
        Ninguno.

    Returns:
        Response: JSON con los ítems de personal serializados, total, página y código HTTP 200.
    """
    current_user = g.usuario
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
@api_permiso_requerido("personnel_show")
def get_one(personnel_id):
    """
    Endpoint API REST para obtener el detalle de un integrante del personal específico.

    Args:
        personnel_id (int): ID del registro solicitado.

    Returns:
        Response: JSON con los datos del personal o error HTTP correspondiente.
    """
    current_user = g.usuario
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    
    persona, error = personnel_services.get_personnel_by_id(personnel_id, current_user=current_user)

    if error == "FORBIDDEN":
        logging.warning(f"API - Acceso denegado (FORBIDDEN): El usuario {user_identifier} intentó consultar el personal ID {personnel_id} fuera de su sector.")
        return personnel_services.errors.forbidden()
    if not persona:
        logging.warning(f"API - Recurso no encontrado: El usuario {user_identifier} consultó el personal inexistente ID {personnel_id}.")
        return jsonify({"error": "Integrante del personal no encontrado."}), 404

    logging.info(f"API - El usuario {user_identifier} consultó el detalle del personal ID {personnel_id}.")
    return jsonify(persona.to_dict()), 200


@bp.route("/types", methods=["GET"])
@api_permiso_requerido("personnel_index")
def get_types():
    """
    Endpoint API REST para devolver el catálogo de tipos de personal.

    Args:
        Ninguno.

    Returns:
        Response: JSON con la lista de tipos de personal.
    """
    types = personnel_services.list_personnel_types()
    return jsonify([t.to_dict() for t in types]), 200


@bp.route("/sectors/<int:sector_id>", methods=["GET"])
@api_permiso_requerido("personnel_index")
def get_by_sector(sector_id):
    """
    Endpoint API REST para devolver el personal de un sector específico.

    Args:
        sector_id (int): ID del sector.

    Returns:
        Response: JSON con la lista de personal activo del sector.
    """
    personal = personnel_services.list_personnel_by_sector(sector_id)
    return jsonify([p.to_dict() for p in personal]), 200


@bp.route("/", methods=["POST"])
@api_permiso_requerido("personnel_new")
def create():
    """
    Endpoint API REST para registrar un nuevo integrante del personal.

    Args:
        Ninguno.

    Returns:
        Response: JSON con el mensaje de éxito y datos del personal creado (201) o errores (400).
    """
    current_user = g.usuario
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
@api_permiso_requerido("personal_update")
def update(personnel_id):
    """
    Endpoint API REST para modificar los datos de un integrante del personal existente.

    Args:
        personnel_id (int): ID del registro a actualizar.

    Returns:
        Response: JSON con el mensaje de éxito y datos actualizados.
    """
    current_user = g.usuario
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    
    data = request.get_json() or {}
    updated_person, error_list, status_code = personnel_services.update_personnel(personnel_id, data, current_user=current_user)

    if error_list:
        if status_code == 403:
            logging.warning(f"API - Acceso denegado (403) al intentar actualizar el personal ID {personnel_id} por {user_identifier}.")
            return personnel_services.errors.forbidden()
        logging.warning(f"API - Error de validación al actualizar el personal ID {personnel_id} por {user_identifier}: {error_list}")
        return jsonify({"errors": error_list}), status_code

    logging.info(f"API - Personal ID {personnel_id} actualizado exitosamente por {user_identifier}.")
    return jsonify({
        "message": "Personal actualizado con éxito.",
        "personnel": updated_person.to_dict()
    }), status_code


@bp.route("/<int:personnel_id>", methods=["DELETE"])
@api_permiso_requerido("personal_destroy")
def delete(personnel_id):
    """
    Endpoint API REST para realizar la baja de un integrante del personal.

    Args:
        personnel_id (int): ID del registro a eliminar/dar de baja.

    Returns:
        Response: JSON con el mensaje de resultado.
    """
    current_user = g.usuario
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    
    success, message, status_code = personnel_services.delete_personnel(personnel_id, current_user=current_user)

    if not success:
        if status_code == 403:
            logging.warning(f"API - Acceso denegado (403) al intentar eliminar el personal ID {personnel_id} por {user_identifier}.")
            return personnel_services.errors.forbidden()
        logging.warning(f"API - Fallo al eliminar el personal ID {personnel_id} por {user_identifier}: {message}")
        return jsonify({"error": message}), status_code

    logging.info(f"API - Operación de baja/eliminación completada para el personal ID {personnel_id} por {user_identifier}.")
    return jsonify({"message": message}), status_code