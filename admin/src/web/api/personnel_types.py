from flask import Blueprint, jsonify, request, current_app
from src.core.services import personnel_services
from src.web.decorators.auth import api_permiso_requerido, g
from src.web.handlers import errors

bp = Blueprint('personnel_types', __name__)

@bp.route("", strict_slashes=False)
@bp.route("/", strict_slashes=False)
@api_permiso_requerido("personnel_type_index")
def get_types():
    """
    Endpoint API REST para devolver el catálogo de tipos de personal.

    Args:
        Ninguno.

    Returns:
        Response: JSON con la lista de tipos de personal y código HTTP 200.
    """
    types = personnel_services.list_personnel_types()
    current_user = g.usuario
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))
    current_app.logger.info(f"API - El usuario {user_identifier} consultó los tipos de personal.")
    return jsonify([t.to_dict() for t in types]), 200