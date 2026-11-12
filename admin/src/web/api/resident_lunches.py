"""Endpoints de generación de almuerzos de residentes (rol Servicio de Alimentación)."""
from flask import Blueprint, current_app, g, jsonify, request

from src.core.services import resident_lunch_service
from src.web.decorators.auth import api_permiso_requerido
from src.web.handlers import errors
from src.web.validators.resident_lunch_validator import (
    validar_payload_almuerzos_residentes,
)

bp = Blueprint("api_resident_lunches", __name__)


def _responder_error(mensaje: str, status: int, details=None):
    """Traduce el código de estado del servicio a la respuesta HTTP estándar."""
    if status == 403:
        return errors.forbidden(description=mensaje, details=details)
    if status == 404:
        return errors.not_found(description=mensaje, details=details)
    if status == 409:
        return errors.conflict(description=mensaje, details=details)
    if status >= 500:
        return errors.internal_server_error()
    return errors.bad_request(description=mensaje, details=details)


@bp.route("", methods=["POST"])
@api_permiso_requerido("resident_lunch_new")
def api_generar_almuerzos_residentes():
    """POST /api/resident-lunches - Genera los almuerzos de los residentes."""
    datos, errores = validar_payload_almuerzos_residentes(request.get_json(silent=True))
    if errores:
        current_app.logger.warning(
            "Usuario %s envió parámetros inválidos en /api/resident-lunches: %s",
            g.usuario.id,
            errores,
        )
        return errors.bad_request(details=errores)

    resultado, mensaje_error, status, detalles_error = resident_lunch_service.generar_almuerzos_residentes(
        usuario_id=g.usuario.id,
        datos=datos,
    )
    if mensaje_error:
        return _responder_error(mensaje_error, status, details=detalles_error)

    return jsonify(resultado), 201

