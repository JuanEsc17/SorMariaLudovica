from flask import Blueprint, request, jsonify, session, current_app
from src.web.handlers import errors
from src.core.database import db
from src.core.models.Sector import Sector
from src.core.models.Usuario import Usuario
from src.core import obtener_sectores
from src.web.decorators.auth import api_permiso_requerido, get_current_user
from src.web.validators.authorization_validator import _es_entero_positivo

bp = Blueprint('sectors', __name__)
url_prefix = "/api/sectors"

@bp.route('/')
@api_permiso_requerido("sector_index")
def api_sectors():
    """
    Devuelve todos los sectores
    Query params:
        - status: si es 'todos', devuelve todos los sectores, si no, solo los activos
    Respuesta:
        - Lista de sectores
    """
    status_param = request.args.get('status')

    sectores = obtener_sectores()

    user = get_current_user()
    current_app.logger.info("Usuario %s consultó los sectores", user.id)

    if status_param == 'todos':
        if not sectores:
            return jsonify({"message": "No se encontraron sectores"})
        return jsonify([s.to_dict() for s in sectores])
    else:
        sectores = [s.to_dict() for s in sectores if s.activo]
        return jsonify(sectores)

@bp.route('/<int:id>')
@api_permiso_requerido("sector_show")
def api_sectors_id(id):
    """
    Devuelve el sector con el id proporcionado
    Path params:
        - id: id del sector
    Respuesta:
        - Sector
    """
    #validar id sea entero
    if not _es_entero_positivo(id):
        return errors.bad_request("El id debe ser un entero positivo")
        
    user = get_current_user()
    current_app.logger.info("Usuario %s consultó el sector %s", user.id, id)
    sector = obtener_sectores(id)
    if not sector:
        return errors.not_found(None)
    return jsonify(sector.to_dict())