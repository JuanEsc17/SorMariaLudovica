from flask import Blueprint, jsonify, session
from src.core.database import db
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.Usuario import Usuario
from src.web.handlers import errors
from src.core import obtener_tipos_personal
from src.web.api.auth import obtener_usuario_desde_peticion

bp = Blueprint('personnel', __name__)
url_prefix = "/api/personnel-types"

ROLES_PERMITIDOS = ["Servicio de Alimentacion", "Jefe de Servicio", "Sector Comedor"]

@bp.route('/')
def api_personnel_types():

    user = obtener_usuario_desde_peticion()
    if not user:
        return errors.unauthorized()

    if not user or not user.rol or user.rol.nombre not in ROLES_PERMITIDOS:
        return errors.forbidden()

    personnel = obtener_tipos_personal()
    return jsonify([p.to_dict() for p in personnel])