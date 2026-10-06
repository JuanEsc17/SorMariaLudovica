from flask import  Blueprint, request, jsonify
from src.web.handlers import errors
from src.core.models.TipoPersonal import TipoPersonal
from src.core.database import db

bp = Blueprint('personnel', __name__)
url_prefix = "/api/personnel-types"

@bp.route('/')
def api_personnel_types():
    """
    Devuelve todos los tipos de personal
    Respuesta:
        - Lista de tipos de personal
    """
    personnel = db.session.query(TipoPersonal).all()
    return jsonify([p.to_dict() for p in personnel])