"""Endpoints de autorización de pedidos de comidas (rol Servicio de Alimentación)"""
from flask import Blueprint, g,jsonify, request

from src.core.services import authorization_service
from src.core.validators.authorization_validator import (
    validar_filtros_autorizacion,
    validar_payload_autorizacion,
    validar_payload_rechazo,
)
from src.web.decorators.auth import api_permiso_requerido
from src.web.handlers import errors

bp = Blueprint("api_authorizations", __name__)

def _responder_error(mensaje: str, status: int):
    """Traduce el código de estado del servicio a la respuesta HTTP estándar."""
    if status == 404:
        return errors.not_found()
    if status == 409:
        return errors.conflict(description=mensaje)
    if status >= 500:
        return errors.internal_server_error()
    return errors.bad_request(description=mensaje)

@bp.route("", methods=["GET"])
@api_permiso_requerido("authorization_index")
def api_listar_autorizaciones():
    """GET /api/authorizations - Lista pedidos pendientes o autorizados con totales"""
    filtros, errores = validar_filtros_autorizacion(request.args)
    if errores:
        return errors.bad_request(details=errores)

    return jsonify(authorization_service.listar_autorizaciones(filtros)), 200


@bp.route("/<int:request_id>", methods=["GET"])
@api_permiso_requerido("authorization_show")
def api_obtener_pedido_para_autorizar(request_id: int):
    """GET /api/authorizations/<id> - Detalle de un pedido para su revisión."""
    pedido, mensaje_error, status = authorization_service.obtener_pedido_para_autorizar(
        pedido_id=request_id
    )
    if mensaje_error:
        return _responder_error(mensaje_error, status)

    return jsonify(pedido), 200


@bp.route("/<int:request_id>", methods=["PUT"])
@api_permiso_requerido("authorization_update")
def api_autorizar_pedido(request_id: int):
    """PUT /api/authorizations/<id> - Autoriza nominadamente las solicitudes de un pedido."""
    datos, errores = validar_payload_autorizacion(request.get_json(silent=True))
    if errores:
        return errors.bad_request(details=errores)

    pedido, mensaje_error, status = authorization_service.autorizar_pedido(
        pedido_id=request_id,
        usuario_id=g.usuario.id,
        decisiones=datos["decisiones"],
    )
    if mensaje_error:
        return _responder_error(mensaje_error, status)

    return jsonify(pedido), 200


@bp.route("/<int:request_id>/reject", methods=["POST"])
@api_permiso_requerido("authorization_reject")
def api_rechazar_pedido(request_id: int):
    """POST /api/authorizations/<id>/reject - Rechaza completamente un pedido."""
    datos, errores = validar_payload_rechazo(request.get_json(silent=True))
    if errores:
        return errors.bad_request(details=errores)

    pedido, mensaje_error, status = authorization_service.rechazar_pedido(
        pedido_id=request_id,
        usuario_id=g.usuario.id,
        motivo=datos.get("motivo"),
    )
    if mensaje_error:
        return _responder_error(mensaje_error, status)

    return jsonify(pedido), 200#se rechaza y cambia sus detalles a no autorizada