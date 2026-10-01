from flask import Blueprint, request, jsonify
from src.web.handlers import errors

bp = Blueprint('sectors', __name__)
url_prefix = "/api/sectors"

sectors_aux = [
    {'id': 1, 'name': 'Sector 1', 'descripcion': 'Descripcion del sector 1', 'status': True},
    {'id': 2, 'name': 'Sector 2', 'descripcion': 'Descripcion del sector 2', 'status': False},
    {'id': 3, 'name': 'Sector 3', 'descripcion': 'Descripcion del sector 3', 'status': True},
]

@bp.route('/')
def api_sectors():
    status_param = request.args.get('status')

    if status_param == 'todos':
        return jsonify(sectors_aux)
    else:
        sectors = [s for s in sectors_aux if s['status']]
        return jsonify(sectors)

@bp.route('/<int:id>')
def api_sectors_id(id):
    try:
        return jsonify(sectors_aux[id-1])
    except IndexError:
        return errors.not_found(None)