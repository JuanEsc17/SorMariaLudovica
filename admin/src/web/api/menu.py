from flask import Blueprint, jsonify, current_app, g
from src.core import obtener_tipo_menues
from src.web.decorators.auth import api_permiso_requerido


bp = Blueprint('menu', __name__)
url_prefix = "/api/menu-types"

@bp.route('', strict_slashes=False)
@bp.route('/', strict_slashes=False)
@api_permiso_requerido("menu_type_index")
def api_menu_types():
    """
    Devuelve todos los tipos de menu.
    Respuesta: 
        - Lista de tipos de menu
    """
    menu_types = obtener_tipo_menues()
    user = g.usuario
    current_app.logger.info("Usuario %s consultó los tipos de menú", user.id)
    return jsonify([p.to_dict() for p in menu_types])
