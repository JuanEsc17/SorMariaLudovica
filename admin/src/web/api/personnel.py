from flask import  Blueprint, request, jsonify
from src.core.services import personnel_services

bp = Blueprint('personnel', __name__, url_prefix = "/api/personnel")


@bp.route('/', methods=["GET"])
def get_all():
    """Devuelve el listado de todo el personal activo."""
    personal = personnel_services.list_all_personnel()
    return jsonify([p.to_dict() for p in personal]), 200

@bp.route("/<int:personnel_id>", methods=["GET"])
def get_one(personnel_id):
    """Devuelve el detalle de un integrante en especifico."""
    persona = personnel_services.get_personnel_by_id(personnel_id)
    if not persona:
        return jsonify({"error": "Integrante del perosnal no encontrado."}), 404

    return jsonify(persona.to_dict()), 200

@bp.route("/types", methods=["GET"])
def get_types():
    """Devuelve el catálogo de tipos de personal"""
    types = personnel_services.list_personnel_types()
    
    return jsonify([t.to_dict() for t in types]), 200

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

@bp.route("/<int:personnel_id>", methods=["DELETE"])
def delete(personnel_id):
    """Realiza la baja lógica de un integrante."""
    success = personnel_services.delete_personnel(personnel_id)
    if not success:
        return jsonify({"error" : "Integrante del personal no encontrado."}), 404

    return jsonify({"message": "Personal dado de baja correctamente."}), 200

