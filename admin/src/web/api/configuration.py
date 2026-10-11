from flask import Blueprint, jsonify
from src.core.services.ajuste_service import AjusteService
from src.web.decorators.auth import api_permiso_requerido

bp = Blueprint("configuration", __name__)


@bp.get("/")
@api_permiso_requerido("configuration_show")
def api_config():
    """Devuelve los parámetros generales para las interfaces operativas.

    Roles: cualquier usuario autenticado con permiso configuration_show.
    Errores: 401 si falta el token, 403 si no tiene permiso.
    """
    return jsonify(AjusteService.todos())
