from flask import  Blueprint, request, jsonify
from src.web.handlers import errors

bp = Blueprint('personnel', __name__)
url_prefix = "/api/personnel-types"

personnel_types_aux = [
    {'id': 1, 'name': 'Mesero', 'descripcion': 'Descripcion del mesero', 'status': True},
    {'id': 2, 'name': 'Cocinero', 'descripcion': 'Descripcion del cocinero', 'status': False},
    {'id': 3, 'name': 'Barman', 'descripcion': 'Descripcion del barman', 'status': True},
]

@bp.route('/')
def api_personnel_types():
    return jsonify(personnel_types_aux) 