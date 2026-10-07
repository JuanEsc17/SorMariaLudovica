from flask import  Blueprint, request, jsonify
from src.core.services import personnel as personnel_service

bp = Blueprint('personnel', __name__, url_prefix = "/api/personnel")


@bp.route('/', methods=["GET"])
def get_all():
    """Devuelve el listado de todo el personal activo."""
    personnel = personnel_services.list_all_personnel()
    return jsonify([p.to_dict() for p in personnel]), 200
