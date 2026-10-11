from flask import Blueprint, jsonify
from src.core.services.ajuste_service import AjusteService
from src.web.api.auth import obtener_usuario_desde_peticion
from src.web.handlers import errors

bp = Blueprint("configuration", __name__)


@bp.get("/")
def api_config():
    """Devuelve los parámetros generales para las interfaces operativas.

    Roles: cualquier usuario autenticado.
    Errores: 401 si falta el token, es inválido o expiró.
    """
    user = obtener_usuario_desde_peticion()
    if not user or not user.activo:
        return errors.unauthorized()

    return jsonify(AjusteService.todos())