from flask import Blueprint, jsonify, current_app
from src.core.services.ajuste_service import AjusteService
from src.web.decorators.auth import api_permiso_requerido, get_current_user

bp = Blueprint("configuration", __name__)


@bp.get("/")
@api_permiso_requerido("configuration_show")
def api_config():
    """Devuelve los parámetros generales para las interfaces operativas.

    Roles: cualquier usuario autenticado con permiso configuration_show.
    Errores: 401 si falta el token, 403 si no tiene permiso.
    """
    user = get_current_user()
    current_app.logger.info("Usuario %s consultó la configuración", user.id)
    return jsonify(AjusteService.todos())
