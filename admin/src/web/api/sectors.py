from flask import Blueprint, request, jsonify
from src.web.handlers import errors
from src.core.database import db
from src.core.models.Sector import Sector

bp = Blueprint('sectors', __name__)
url_prefix = "/api/sectors"

@bp.route('/')
def api_sectors():
    """
    Devuelve todos los sectores
    Query params:
        - status: si es 'todos', devuelve todos los sectores, si no, solo los activos
    Respuesta:
        - Lista de sectores
    """
    status_param = request.args.get('status')

    if status_param == 'todos':
        sectors = db.session.query(Sector).all()
        if not sectors:
            return jsonify({"message": "No se encontraron sectores"})
        return jsonify([s.to_dict() for s in sectors])
    else:
        sectors = [s.to_dict() for s in db.session.query(Sector).all() if s.activo]
        return jsonify(sectors)

@bp.route('/<int:id>')
def api_sectors_id(id):
    """
    Devuelve el sector con el id proporcionado
    Path params:
        - id: id del sector
    Respuesta:
        - Sector
    """
    sector = db.session.query(Sector).get(id)
    if not sector:
        return errors.not_found(None)
    return jsonify(sector.to_dict())