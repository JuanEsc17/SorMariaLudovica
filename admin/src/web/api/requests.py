"""Endpoints de pedidos de comidas (rol Jefe de Servicio)"""
from typing import Optional, Tuple
from flask import Blueprint, jsonify, request

from src.core.models.Usuario import Usuario
from src.core.services import request_service
from src.core.validators.request_validator import (
    validar_creacion_pedido,
    validar_filtros_listado,
    validar_modificacion_pedido,
)
from src.web.api.auth import obtener_usuario_desde_peticion
from src.web.handlers import errors

bp = Blueprint("api_requests", __name__)

ROLES_PERMITIDOS = ["Jefe de Servicio"]


def _obtener_jefe_autenticado() -> Tuple[Optional[Usuario], Optional[Tuple]]:
    """Verifica autenticación, rol Jefe de Servicio y asignación a un sector.
    debe retornarse directamente como respuesta HTTP.
    """
    user = obtener_usuario_desde_peticion()
    if not user or not user.activo:
        return None, errors.unauthorized()
    if not user.rol or user.rol.nombre not in ROLES_PERMITIDOS:
        return None, errors.forbidden()
    if user.sector_id is None:
        return None, errors.forbidden()
    return user, None


@bp.route("", methods=["GET"])
def api_listar_pedidos():
    """GET /api/requests - Lista los pedidos del sector del usuario autenticado."""
    user, error_resp = _obtener_jefe_autenticado()
    if error_resp:
        return error_resp

    filtros, errores = validar_filtros_listado(request.args)
    if errores:
        return errors.bad_request(details=errores)

    # El sector sale SIEMPRE del usuario autenticado, nunca del cliente
    resultado = request_service.listar_pedidos(user.sector_id, filtros)
    return jsonify(resultado), 200


@bp.route("", methods=["POST"])
def api_crear_pedido():
    """POST /api/requests - Crea un nuevo pedido nominado para el sector."""
    user, error_resp = _obtener_jefe_autenticado()
    if error_resp:
        return error_resp

    datos_limpios, errores = validar_creacion_pedido(request.get_json(silent=True))
    if errores:
        return errors.bad_request(details=errores)

    pedido_creado, mensaje_error, status_code = request_service.crear_pedido(
        sector_id=user.sector_id,
        usuario_id=user.id,
        datos=datos_limpios,
    )

    if mensaje_error:
        if status_code == 409:
            return errors.conflict(description=mensaje_error)
        return errors.bad_request(description=mensaje_error)

    return jsonify(pedido_creado), 201


@bp.route("/<int:request_id>", methods=["GET"])
def api_obtener_pedido(request_id: int):
    """GET /api/requests/<id> - Obtiene el detalle completo de un pedido."""
    user, error_resp = _obtener_jefe_autenticado()
    if error_resp:
        return error_resp

    pedido, mensaje_error, status_code = request_service.obtener_pedido(
        pedido_id=request_id,
        sector_id=user.sector_id,
    )

    if mensaje_error:
        if status_code == 404:
            return errors.not_found()
        if status_code == 403:
            return errors.forbidden()
        return errors.bad_request(description=mensaje_error)

    return jsonify(pedido), 200


@bp.route("/<int:request_id>", methods=["PUT"])
def api_modificar_pedido(request_id: int):
    """PUT /api/requests/<id> - Modifica un pedido en estado confirmado."""
    user, error_resp = _obtener_jefe_autenticado()
    if error_resp:
        return error_resp

    datos_limpios, errores = validar_modificacion_pedido(request.get_json(silent=True))
    if errores:
        return errors.bad_request(details=errores)

    pedido_actualizado, mensaje_error, status_code = request_service.modificar_pedido(
        pedido_id=request_id,
        sector_id=user.sector_id,
        datos=datos_limpios,
    )

    if mensaje_error:
        if status_code == 404:
            return errors.not_found()
        if status_code == 403:
            return errors.forbidden()
        if status_code == 409:
            return errors.conflict(description=mensaje_error)
        return errors.bad_request(description=mensaje_error)

    return jsonify(pedido_actualizado), 200


@bp.route("/<int:request_id>", methods=["DELETE"])
def api_eliminar_pedido(request_id: int):
    """DELETE /api/requests/<id> - Elimina un pedido en estado confirmado."""
    user, error_resp = _obtener_jefe_autenticado()
    if error_resp:
        return error_resp

    exito, mensaje_error, status_code = request_service.eliminar_pedido(
        pedido_id=request_id,
        sector_id=user.sector_id,
    )

    if mensaje_error:
        if status_code == 404:
            return errors.not_found()
        if status_code == 403:
            return errors.forbidden()
        if status_code == 409:
            return errors.conflict(description=mensaje_error)
        return errors.bad_request(description=mensaje_error)

    return jsonify({"message": "Pedido eliminado exitosamente"}), 200