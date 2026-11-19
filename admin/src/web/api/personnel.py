from flask import Blueprint, jsonify, request, current_app
from src.core.services import personnel_services
from src.core.services.ajuste_service import AjusteService
from src.web.decorators.auth import api_permiso_requerido, g
from src.web.handlers import errors

bp = Blueprint('personnel', __name__)


def _responder_error(status_code: int, error_list: list[str] | str):
    """Mapea códigos del servicio a las respuestas de error estándar de la API."""
    descripcion = error_list[0] if isinstance(error_list, list) and error_list else str(error_list)
    if status_code == 403:
        return errors.forbidden(description=descripcion)
    if status_code == 404:
        return errors.not_found(description=descripcion)
    if status_code == 409:
        return errors.conflict(description=descripcion)
    return errors.bad_request(description="Datos inválidos.", details=error_list if isinstance(error_list, list) else [error_list])


@bp.route('', methods=["GET"], strict_slashes=False)
@bp.route('/', methods=["GET"], strict_slashes=False)
@api_permiso_requerido("personnel_index")
def get_all():
    """Listado de personal con paginación, filtros y alcance por sector."""
    current_user = g.usuario
    filters = request.args.to_dict()

    default_per_page = AjusteService.items_por_pagina()
    try:
        page = max(1, int(filters.get("page", 1)))
        per_page = max(1, int(filters.get("per_page", default_per_page)))
    except (ValueError, TypeError):
        return errors.bad_request(description="Los parámetros 'page' y 'per_page' deben ser números enteros positivos.")

    filters["per_page"] = per_page
    results, total = personnel_services.list_all_personnel(filters, current_user=current_user)

    current_app.logger.info("API - Usuario %s consultó listado de personal (%s items).", current_user.id, total)

    return jsonify({
        "items": [p.to_dict() for p in results],
        "total": total,
        "page": page,
        "per_page": per_page
    }), 200


@bp.route("/<int:personnel_id>", methods=["GET"])
@api_permiso_requerido("personnel_show")
def get_one(personnel_id):
    """Detalle de un personal validando pertenencia de sector."""
    persona, error = personnel_services.get_personnel_by_id(personnel_id, current_user=g.usuario)

    if error == "FORBIDDEN":
        return errors.forbidden(description="No tiene permisos para consultar personal fuera de su sector.")
    if not persona:
        return errors.not_found(description="Personal no encontrado.")

    current_app.logger.info("API - Usuario %s consultó detalle del personal ID %s.", g.usuario.id, personnel_id)
    return jsonify(persona.to_dict()), 200


@bp.route("", methods=["POST"], strict_slashes=False)
@bp.route("/", methods=["POST"], strict_slashes=False)
@api_permiso_requerido("personnel_new")
def create():
    """Alta de nuevo personal."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return errors.bad_request(description="El cuerpo de la petición debe ser un objeto JSON válido.")

    new_person, error_list, status_code = personnel_services.create_personnel(data)
    if error_list:
        return _responder_error(status_code, error_list)

    current_app.logger.info("API - Personal ID %s registrado por usuario %s.", new_person.id, g.usuario.id)
    return jsonify({
        "message": "Personal registrado con éxito.",
        "personnel": new_person.to_dict()
    }), 201


@bp.route("/<int:personnel_id>", methods=["PUT"])
@api_permiso_requerido("personnel_update")
def update(personnel_id):
    """Modificación de personal."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return errors.bad_request(description="El cuerpo de la petición debe ser un objeto JSON válido.")

    updated_person, error_list, status_code = personnel_services.update_personnel(personnel_id, data, current_user=g.usuario)
    if error_list:
        return _responder_error(status_code, error_list)

    current_app.logger.info("API - Personal ID %s actualizado por usuario %s.", personnel_id, g.usuario.id)
    return jsonify({
        "message": "Personal actualizado con éxito.",
        "personnel": updated_person.to_dict()
    }), 200


@bp.route("/<int:personnel_id>", methods=["DELETE"])
@api_permiso_requerido("personnel_destroy")
def delete(personnel_id):
    """Baja física o lógica de personal."""
    success, message, status_code = personnel_services.delete_personnel(personnel_id, current_user=g.usuario)
    if not success:
        return _responder_error(status_code, message)

    current_app.logger.info("API - Personal ID %s eliminado/dado de baja por usuario %s.", personnel_id, g.usuario.id)
    return jsonify({"message": message}), 200