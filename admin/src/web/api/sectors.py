from flask import Blueprint, request, jsonify, session
from src.web.handlers import errors
from src.core.database import db
from src.core.models.Sector import Sector
from src.core.models.Usuario import Usuario
from src.web.api.auth import obtener_usuario_desde_peticion
from src.core import obtener_sectores

bp = Blueprint('sectors', __name__)
url_prefix = "/api/sectors"

ROLES_PERMITIDOS = ["Servicio de Alimentacion", "Sector Comedor"]

@bp.route('/')
def api_sectors():
    """
    Devuelve todos los sectores
    Query params:
        - status: si es 'todos', devuelve todos los sectores, si no, solo los activos
    Respuesta:
        - Lista de sectores
    """
    user = obtener_usuario_desde_peticion()
    if not user:
        return errors.unauthorized(None)
    if user.rol.nombre not in ROLES_PERMITIDOS:
        return errors.forbidden(None)

    status_param = request.args.get('status')

    sectores = obtener_sectores()

    if status_param == 'todos':
        if not sectores:
            return jsonify({"message": "No se encontraron sectores"})
        return jsonify([s.to_dict() for s in sectores])
    else:
        sectores = [s.to_dict() for s in sectores if s.activo]
        return jsonify(sectores)

@bp.route('/<int:id>')
def api_sectors_id(id):
    """
    Devuelve el sector con el id proporcionado
    Path params:
        - id: id del sector
    Respuesta:
        - Sector
    """
    user = obtener_usuario_desde_peticion()
    if not user:
        return errors.unauthorized(None)
    if user.rol.nombre not in ROLES_PERMITIDOS:
        return errors.forbidden(None)

    sector = obtener_sectores(id)
    if not sector:
        return errors.not_found(None)
    return jsonify(sector.to_dict())