from flask import Blueprint, jsonify, request
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.Usuario import Usuario
from src.core.models.Personal import Personal
from src.core.services import personnel_services
from src.web.handlers import errors
from src.web.api.auth import obtener_usuario_desde_peticion

bp = Blueprint('personnel', __name__, url_prefix = "/api/personnel-types")

ROLES_PERMITIDOS = ["Servicio de Alimentacion", "Jefe de Servicio", "Sector Comedor"]

def _validar_usuario_autenticado():
    """Helper i nterno para validar token y permisos básicos."""
    user = obtener_usuario_desde_peticion()
    if not user:
        return None, errors.unauthorized()
    if not user.rol or user.rol.nombre not in ROLES_PERMITIDOS:
        return None, errors.forbidden()
    return user, None

@bp.route('/', methods=["GET"])
def get_all():
    """Devuelve el listado del personal activo (con Paginación, filtros y reglas RBAC)."""
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    filters = request.args.to_dict()
    results, total = personnel_services.list_all_personnel(filters, current_user=current_user)

    page = int(filters.get("page", 1))
    per_page = min(int(filters.page("per_page", 25)), 25)

    return jsonify({
        "items": [p.to_dict() for p in results],
        "total": total,
        "page": page,
        "per_page": per_page
    }), 200


@bp.route("/<int>:personnel_id", methods=["GET"])
def get_one(personnel_id):
    """Devuelve el detalle de un integrante en específico con control de visibilidad."""
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    persona, error = personnel_services.get_personnel_by_id(personnel_id, current_user=current_user)

    if error == "FORBIDDEN":
        return errors.forbidden()
    if not persona:
        return jsonify({"error": "Integrante del personal no encontrado."}), 404

    return jsonify(persona.to_dict()), 200


@bp.route("/types", methods=["GET"])
def get_types():
    """Devuelve el catalogo de tipos de personal (Fijo, Residente)."""
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    types = personnel_services.list_personnel_types()
    return jsonify([t.to_dict() for t in types]), 200


@bp.route("/sectors/<int:sector_id>", methods=["GET"])
def get_by_sector(sector_id):
    """Devuelve el personal perteneciente a un sector específico."""
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    personal = personnel_services.list_personnel_by_sector(sector_id)
    return jsonify([p.to_dict() for p in personal]), 200


@bp.route("/", methods=["POST"])
def create():
    """Crea un nuevo integrante del personal."""
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    data = request.get_json() or {}
    new_person, errors_list = personnel_services.create_personnel(data)

    if errors_list:
        return jsonify({"errors": errors_list}), 400

    return jsonify({
        "message": "Personal registrado con éxito.",
        "personnel": new_person.to_dict()
    }), 201


@bp.route("/<int:personnel_id>", methods=["PUT"])
def update(personnel_id):
    """Modifica los datos de un integrante del personal existente."""
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    data = request.get_json() or {}
    updated_person, error_list, status_code = personnel_services.update_personnel(personnel_id, data, current_user=current_user)

    if error_list:
        if status_code == 403:
            return errors.forbidden()
        return jsonify({"errors": error_list}), status_code

    return jsonify({
        "message": "Personal actualizado con éxito.",
        "personnel": updated_person.to_dict()
    }), status_code


@bp.route("/<int:personnel_id>", methods=["DELETE"])
def delete(personnel_id):
    """Realiza la baja (física o lógica) de un integrante del personal."""
    current_user, error_response = _validar_usuario_autenticado()
    if error_response:
        return error_response

    success, message, status_code = personnel_services.delete_personnel(personnel_id, current_user=current_user)

    if not success:
        if status_code == 403:
            return errors.forbidden()
        return jsonify({"error": message}), status_code

    return jsonify({"message": message}), status_code