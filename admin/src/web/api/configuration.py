from flask import Blueprint, jsonify, request, session
from src.web.handlers import errors
from src.core.database import db
from src.core.models.ConfiguracionSistema import ConfiguracionSistema
from src.core.models.Usuario import Usuario
from src.core import obtener_configuracion_sistema
from src.web.api.auth import obtener_usuario_desde_peticion

bp = Blueprint('configuration', __name__)
url_prefix = "/api/configuration"

@bp.route('/')
def api_config():
    """
    Devuelve la configuracion.
    Respuesta: 
        - Configuracion
    """
    user = obtener_usuario_desde_peticion()
    if not user:
        return errors.unauthorized()

    if not user or not user.rol or user.rol.nombre != 'Administrador':
        return errors.forbidden()
    
    config = obtener_configuracion_sistema()
    return jsonify(config.to_dict())