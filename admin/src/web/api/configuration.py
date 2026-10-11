from flask import Blueprint, jsonify, request, session
from src.web.handlers import errors
from src.core.database import db
from src.core.models.ConfiguracionSistema import ConfiguracionSistema
from src.core.models.Usuario import Usuario
from src.core import obtener_configuracion_sistema
from src.web.api.auth import obtener_usuario_desde_peticion
from src.web.decorators.auth import api_permiso_requerido

bp = Blueprint('configuration', __name__)
url_prefix = "/api/configuration"

@bp.route('/')
@api_permiso_requerido("configuration_show")
def api_config():
    """
    Devuelve la configuracion.
    Respuesta: 
        - Configuracion
    """
    config = obtener_configuracion_sistema()
    return jsonify(config.to_dict())