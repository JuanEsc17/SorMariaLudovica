from flask import Blueprint, request, jsonify, session
from src.web.handlers import errors
from src.core.database import db
from src.core.models.TipoMenu import TipoMenu
from src.core.models.Usuario import Usuario
from src.core import obtener_tipo_menues
from src.web.api.auth import obtener_usuario_desde_peticion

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
    
    user = obtener_usuario_desde_peticion()
    if not user:
        return errors.unauthorized()
    if not user or not user.rol or user.rol.nombre not in ROLES_PERMITIDOS:
        return errors.forbidden()
    
    menu_types = obtener_tipo_menues()
    if not menu_types:
        return jsonify({"message":"No se encontraron tipos de menu"})
    return jsonify([p.to_dict() for p in menu_types])
