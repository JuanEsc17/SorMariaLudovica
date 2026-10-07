from flask import Blueprint, jsonify, session
from src.core.database import db
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.Usuario import Usuario
from src.web.handlers import errors

bp = Blueprint('personnel', __name__)
url_prefix = "/api/personnel-types"

ROLES_PERMITIDOS = ["Servicio de Alimentacion", "Jefe de Servicio", "Sector Comedor"]

@bp.route('/')
def api_personnel_types():

    print(session.get('user_id'))
    user_id = session.get('user_id')
    if not user_id:
        return errors.unauthorized()

    user = db.session.get(Usuario, user_id)
    if not user or not user.rol or user.rol.nombre not in ROLES_PERMITIDOS:
        return errors.forbidden()

    personnel = db.session.query(TipoPersonal).all()
    return jsonify([p.to_dict() for p in personnel])