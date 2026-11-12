"""Endpoints para consulta de fechas con pedidos registrados (rol Servicio de Alimentación)."""
from flask import Blueprint, current_app, g, jsonify, request

from src.core.services import authorization_service
from src.web.decorators.auth import api_permiso_requerido
from src.web.handlers import errors
from src.web.validators.authorization_validator import validar_filtros_fechas_autorizacion

bp = Blueprint("api_authorization_dates", __name__)


@bp.route("", methods=["GET"], strict_slashes=False)
@bp.route("/", methods=["GET"], strict_slashes=False)
@api_permiso_requerido("authorization_date_index")
def api_fechas_con_pedidos():
    """GET /api/authorization-dates - Lista fechas del rango que tienen pedidos y sus totales."""
    filtros, errores = validar_filtros_fechas_autorizacion(request.args)
    if errores:
        current_app.logger.warning(
            "Usuario %s envió parámetros inválidos en /api/authorization-dates: %s",
            g.usuario.id, errores,
        )
        return errors.bad_request(details=errores)

    fechas = authorization_service.obtener_fechas_con_pedidos(filtros)
    return jsonify(fechas), 200

