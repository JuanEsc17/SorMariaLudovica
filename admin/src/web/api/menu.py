from flask import Blueprint, request, jsonify
from src.web.handlers import errors
from src.core.database import db
from src.core.models.TipoMenu import TipoMenu

bp = Blueprint('menu', __name__)
url_prefix = "/api/menu-types"

@bp.route('/')
def api_menu_types():
    """
    Devuelve todos los tipos de menu.
    Respuesta: 
        - Lista de tipos de menu
    """
    menu_types = db.session.query(TipoMenu).all()
    if not menu_types:
        return jsonify({"message":"No se encontraron tipos de menu"})
    return jsonify([p.to_dict() for p in menu_types])
