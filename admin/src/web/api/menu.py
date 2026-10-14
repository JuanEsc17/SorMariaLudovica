from flask import Blueprint, request, jsonify, session
from src.web.handlers import errors
from src.core.database import db
from src.core.models.TipoMenu import TipoMenu
from src.core.models.Usuario import Usuario
from src.core import obtener_tipo_menues
from src.web.api.auth import obtener_usuario_desde_peticion
from src.web.decorators.auth import api_permiso_requerido


bp = Blueprint('menu', __name__)
url_prefix = "/api/menu-types"

@bp.route('/')
@api_permiso_requerido("menu_type_index")
def api_menu_types():
    """
    Devuelve todos los tipos de menu.
    Respuesta: 
        - Lista de tipos de menu
    """
    menu_types = obtener_tipo_menues()
    current_app.logger.info("Usuario %s consultó los tipos de menú", g.usuario.id)
    return jsonify([p.to_dict() for p in menu_types])
