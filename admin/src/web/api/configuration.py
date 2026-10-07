from flask import Blueprint, jsonify, request, session
from src.web.handlers import errors
from src.core.database import db
from src.core.models.ConfiguracionSistema import ConfiguracionSistema
from src.core.models.Usuario import Usuario

bp = Blueprint('configuration', __name__)
url_prefix = "/api/configuration"

@bp.route('/')
def api_config():
    """
    Devuelve la configuracion.
    Respuesta: 
        - Configuracion
    """
    user_id = session.get('user_id')
    if not user_id:
        return errors.unauthorized()

    user = db.session.get(Usuario, user_id)
    if not user or not user.rol or user.rol.nombre != 'Administrador':
        return errors.forbidden()
    
    config = db.session.query(ConfiguracionSistema).first()
    return jsonify(config.to_dict())