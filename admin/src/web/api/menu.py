from flask import Blueprint, request, jsonify, session
from src.web.handlers import errors
from src.core.database import db
from src.core.models.TipoMenu import TipoMenu
from src.core.models.Usuario import Usuario

bp = Blueprint('menu', __name__)
url_prefix = "/api/menu-types"

ROLES_PERMITIDOS = ["Jefe de Servicio", "Servicio de Alimentacion", "Sector Comedor"]

@bp.route('/')
def api_menu_types():
    """
    Devuelve todos los tipos de menu.
    Respuesta: 
        - Lista de tipos de menu
    """
    
    user_id = session.get('user_id')
    if not user_id:
        return errors.unauthorized()

    user = db.session.get(Usuario, user_id)
    if not user or not user.rol or user.rol.nombre not in ROLES_PERMITIDOS:
        return errors.forbidden()
    
    menu_types = db.session.query(TipoMenu).all()
    if not menu_types:
        return jsonify({"message":"No se encontraron tipos de menu"})
    return jsonify([p.to_dict() for p in menu_types])
