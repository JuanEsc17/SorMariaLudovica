from flask import  Blueprint, request, jsonify
from src.core.services import personnel_services

bp = Blueprint('personnel', __name__, url_prefix = "/api/personnel")


@bp.route('/', methods=["GET"])
def get_all():
    """Devuelve el listado de todo el personal activo (con paginación y filtros)."""
    filters = request.args.to_dict()
    personal = personnel_services.list_all_personnel(filters)
    return jsonify([p.to_dict() for p in personal]), 200


@bp.route("/<int:personnel_id>", methods=["GET"])
def get_one(personnel_id):
    """Devuelve el detalle de un integrante en especifico."""
    persona = personnel_services.get_personnel_by_id(personnel_id)
    if not persona:
        return jsonify({"error": "Integrante del personal no encontrado."}), 404

    return jsonify(persona.to_dict()), 200


@bp.route("/types", methods=["GET"])
def get_types():
    """Devuelve el catálogo de tipos de personal"""
    types = personnel_services.list_personnel_types()
    
    return jsonify([t.to_dict() for t in types]), 200


@bp.route("/sectors/<int:sector_id>", methods=["GET"])
def get_by_sector(sector_id):
    """Devuelve el personal perteneciente a un sector especifico."""
    personal = personnel_services.list_personnel_by_sector(sector_id)

    return jsonify([p.to_dict() for p in personal]), 200


@bp.route("/", methods=["POST"])
def create():
    """Crea un nuevo integrante del personal."""
    data = request.get_json() or {}
    new_person, errors = personnel_services.create_personnel(data)

    if errors:
        return jsonify({"errors": errors}), 400

    return jsonify({
        "message" : "Personal registrado con éxito.",
        "personnel" : new_person.to_dict()
    }), 201


@bp.route("/<int:personnel_id>", methods=["PUT"])
def update(personnel_id):
    """Modifica los datos de un integrante del personal existente."""
    data = request.get_json() or {}
    updated_person, errors = personnel_services.update_personnel(personnel_id, data)

    if errors: 
        if "no encontrado" in "".join(errors).lower():
            return jsonify({"errors": errors}), 404
        status_code = 409 if any("DNI" in err for err in errors) else 400
        return jsonify({"errors": errors}), status_code

    return jsonify({
        "message": "Personal actualizado con éxito.",
        "personnel": updated_person.to_dict()
    }), 200


@bp.route("/<int:personnel_id>", methods=["DELETE"])
def delete(personnel_id):
    """Realiza la baja (física o lógica) de un integrante."""
    success, error_msg = personnel_services.delete_personnel(personnel_id)
    if not success:
        return jsonify({"error": error_msg or "Integrante del personal no encontrado."}), 404

    return jsonify({"message": "Personal dado de baja correctamente."}), 200

