from flask import Blueprint, request, jsonify
from src.web.handlers import errors

bp = Blueprint('menu', __name__)
url_prefix = "/api/menu-types"

menu_types_aux = [
    {'id': 1, 'name': 'Entrada', 'descripcion': 'Descripcion de la entrada', 'status': True},
    {'id': 2, 'name': 'Plato Principal', 'descripcion': 'Descripcion del plato principal', 'status': False},
    {'id': 3, 'name': 'Postre', 'descripcion': 'Descripcion del postre', 'status': True},
]

@bp.route('/')
def api_menu_types():
    return jsonify(menu_types_aux)