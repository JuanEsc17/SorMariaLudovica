from flask import Blueprint, request, jsonify, current_app, g
from src.web.handlers import errors
from src.core import obtener_sectores
from src.core.services import personnel_services
from src.web.decorators.auth import api_permiso_requerido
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

    sectores = sorted(obtener_sectores(), key=lambda s: s.id)

    user = g.usuario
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
        
    user = g.usuario
    current_app.logger.info("Usuario %s consultó el sector %s", user.id, id)
    sector = obtener_sectores(id)
    if not sector:
        return errors.not_found(None)
    return jsonify(sector.to_dict())

@bp.route("/<int:sector_id>/personnel", methods=["GET"])
@api_permiso_requerido("personnel_index")
def get_by_sector(sector_id):
    """
    Endpoint API REST para devolver el personal de un sector específico.

    Args:
        sector_id (int): ID del sector.

    Returns:
        Response: JSON con la lista de personal activo del sector o respuesta de error (403, 404).
    """
    current_user = g.usuario
    personal, error_msg, status_code = personnel_services.list_personnel_by_sector(sector_id, current_user=current_user)
    if status_code == 403:
        return errors.forbidden(description=error_msg)
    if status_code == 404:
        return errors.not_found(description=error_msg)
    return jsonify([p.to_dict() for p in personal]), 200