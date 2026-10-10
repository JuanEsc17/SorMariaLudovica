"""Endpoints de autorización de pedidos de comidas (rol Servicio de Alimentación)"""
from typing import Optional, Tuple
from flask import Blueprint, jsonify, request

from src.core.models.Usuario import Usuario
from src.core.services import authorization_service
from src.core.validators.authorization_validator import (
    validar_filtros_autorizacion,
    validar_payload_autorizacion,
    validar_payload_rechazo,
)
from src.web.api.auth import obtener_usuario_desde_peticion
from src.web.handlers import errors

bp = Blueprint("api_authorizations", __name__)

ROLES_PERMITIDOS = ["Servicio de Alimentacion", "Servicio de Alimentación"]


def _obtener_usuario_autorizador() -> Tuple[Optional[Usuario], Optional[Tuple]]:
    #Verifica autenticación y permisos de Servicio de Alimentación.
    user = obtener_usuario_desde_peticion()
    if not user or not user.activo:
        return None, errors.unauthorized()
    if not user.rol or user.rol.nombre not in ROLES_PERMITIDOS:
        return None, errors.forbidden()
    return user, None


@bp.route("", methods=["GET"])
def api_listar_autorizaciones():
    #GET /api/authorizations - Lista pedidos pendientes o autorizados con totales
    user, error_resp = _obtener_usuario_autorizador()
    if error_resp:
        return error_resp

    filtros, errores = validar_filtros_autorizacion(request.args)
    if errores:
        return errors.bad_request(details=errores)

    resultado = authorization_service.listar_autorizaciones(filtros)
    return jsonify(resultado), 200


@bp.route("/<int:request_id>", methods=["GET"])
def api_obtener_pedido_para_autorizar(request_id: int):
    #GET /api/authorizations/<id> - Detalle completo de un pedido para su revisión
    user, error_resp = _obtener_usuario_autorizador()
    if error_resp:
        return error_resp

    pedido, mensaje_error, status_code = authorization_service.obtener_pedido_para_autorizar(
        pedido_id=request_id
    )

    if mensaje_error:
        if status_code == 404:
            return errors.not_found()
        return errors.bad_request(description=mensaje_error)

    return jsonify(pedido), 200


@bp.route("/<int:request_id>", methods=["PUT"])
def api_autorizar_pedido(request_id: int):
    #PUT /api/authorizations/<id> - Autoriza nominadamente las solicitudes de un pedido o el pedido en general
    user, error_resp = _obtener_usuario_autorizador()
    if error_resp:
        return error_resp

    datos_limpios, errores = validar_payload_autorizacion(request.get_json(silent=True))
    if errores:
        return errors.bad_request(details=errores)

    pedido_actualizado, mensaje_error, status_code = authorization_service.autorizar_pedido(
        pedido_id=request_id,
        usuario_id=user.id,
        decisiones=datos_limpios["decisiones"],
    )

    if mensaje_error:
        if status_code == 404:
            return errors.not_found()
        if status_code == 409:
            return errors.conflict(description=mensaje_error)
        return errors.bad_request(description=mensaje_error)

    return jsonify(pedido_actualizado), 200


@bp.route("/<int:request_id>/reject", methods=["POST"])
def api_rechazar_pedido(request_id: int):
    #POST /api/authorizations/<id>/reject - Rechaza completamente un pedido.
    user, error_resp = _obtener_usuario_autorizador()
    if error_resp:
        return error_resp

    datos_limpios, errores = validar_payload_rechazo(request.get_json(silent=True))
    if errores:
        return errors.bad_request(details=errores)

    pedido_rechazado, mensaje_error, status_code = authorization_service.rechazar_pedido(
        pedido_id=request_id,
        usuario_id=user.id,
        motivo=datos_limpios.get("motivo"),
    )

    if mensaje_error:
        if status_code == 404:
            return errors.not_found()
        if status_code == 409:
            return errors.conflict(description=mensaje_error)
        return errors.bad_request(description=mensaje_error)

    return jsonify(pedido_rechazado), 200#se rechaza y cambia sus detalles a no autorizada