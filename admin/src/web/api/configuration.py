from flask import Blueprint, jsonify, current_app, g
from src.core.services.ajuste_service import AjusteService
from src.web.decorators.auth import api_permiso_requerido

bp = Blueprint("configuration", __name__)


@bp.get("/")
def api_config():
    """Devuelve los parámetros generales para las interfaces operativas.
    Rol(es): cualquier usuario, autenticado o no.
    Errores: ninguno.
    """
    usuario = getattr(g, "usuario", None)
    usuario_id = getattr(usuario, "id", "anónimo")
    current_app.logger.info("Usuario %s consultó la configuración", usuario_id)
    return jsonify(AjusteService.todos()), 200
