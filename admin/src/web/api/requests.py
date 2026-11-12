"""Endpoints de pedidos de comidas (rol Jefe de Servicio)."""
from flask import Blueprint, g, jsonify, request,current_app

from src.core.services import request_service
from src.web.decorators.auth import api_permiso_requerido
from src.web.handlers import errors
from src.web.validators.request_validator import (
    validar_creacion_pedido,
    validar_filtros_listado,
    validar_modificacion_pedido,
)

bp = Blueprint("api_requests", __name__)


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


def _sector_del_usuario():
    """Devuelve el sector del usuario autenticado, o None si no tiene uno asignado."""
    sector_id = g.usuario.sector_id
    if sector_id is None:
        current_app.logger.warning(
            "Usuario %s intentó operar con pedidos sin tener un sector asignado.",
            g.usuario.id,
        )
    return sector_id


@bp.route("", methods=["GET"])
@api_permiso_requerido("request_index")
def api_listar_pedidos():
    """GET /api/requests - Lista los pedidos del sector del usuario autenticado."""
    sector_id = _sector_del_usuario()
    if sector_id is None:
        return errors.forbidden()

    filtros, errores = validar_filtros_listado(request.args)
    if errores:
        current_app.logger.warning(
            "Usuario %s envió filtros inválidos al listar pedidos: %s",
            g.usuario.id, errores,
        )
        return errors.bad_request(details=errores)

    current_app.logger.info(
        "Usuario %s consultó el listado de pedidos del sector %s.",
        g.usuario.id, sector_id,
    )
    # El sector sale SIEMPRE del usuario autenticado, nunca del cliente
    return jsonify(request_service.listar_pedidos(sector_id, filtros)), 200


@bp.route("", methods=["POST"])
@api_permiso_requerido("request_new")
def api_crear_pedido():
    """POST /api/requests - Crea un nuevo pedido nominado para el sector."""
    sector_id = _sector_del_usuario()
    if sector_id is None:
        return errors.forbidden()

    datos, errores = validar_creacion_pedido(request.get_json(silent=True))
    if errores:
        current_app.logger.warning(
            "Usuario %s envió un pedido inválido (sector %s): %s",
            g.usuario.id, sector_id, errores,
        )
        return errors.bad_request(details=errores)

    resultado, mensaje_error, status, detalles_error = request_service.crear_pedido(
        sector_id=sector_id,
        usuario_id=g.usuario.id,
        datos=datos,
    )
    if mensaje_error:
        return _responder_error(mensaje_error, status, details=detalles_error)

    if isinstance(resultado, list):
        ids = [p["id"] for p in resultado]
        current_app.logger.info(
            "Usuario %s creó %s pedidos (IDs: %s) para el sector %s.",
            g.usuario.id, len(resultado), ids, sector_id,
        )
    else:
        current_app.logger.info(
            "Usuario %s creó el pedido %s (sector %s).",
            g.usuario.id, resultado["id"], sector_id,
        )
    return jsonify(resultado), 201


@bp.route("/<int:request_id>", methods=["GET"])
@api_permiso_requerido("request_show")
def api_obtener_pedido(request_id: int):
    """GET /api/requests/<id> - Obtiene el detalle completo de un pedido."""
    sector_id = _sector_del_usuario()
    if sector_id is None:
        return errors.forbidden()

    pedido, mensaje_error, status = request_service.obtener_pedido(
        pedido_id=request_id,
        sector_id=sector_id,
    )
    if mensaje_error:
        return _responder_error(mensaje_error, status)

    current_app.logger.info("Usuario %s consultó el pedido %s.", g.usuario.id, request_id)
    return jsonify(pedido), 200


@bp.route("/<int:request_id>", methods=["PUT"])
@api_permiso_requerido("request_update")
def api_modificar_pedido(request_id: int):
    """PUT /api/requests/<id> - Modifica un pedido en estado confirmado."""
    sector_id = _sector_del_usuario()
    if sector_id is None:
        return errors.forbidden()
    datos, errores = validar_modificacion_pedido(request.get_json(silent=True))
    if errores:
        current_app.logger.warning(
            "Usuario %s envió datos inválidos al modificar el pedido %s: %s",
            g.usuario.id, request_id, errores,
        )
        return errors.bad_request(details=errores)

    pedido, mensaje_error, status, detalles_error = request_service.modificar_pedido(
        pedido_id=request_id,
        sector_id=sector_id,
        datos=datos,
    )
    if mensaje_error:
        return _responder_error(mensaje_error, status, details=detalles_error)

    current_app.logger.info("Usuario %s modificó el pedido %s.", g.usuario.id, request_id)
    return jsonify(pedido), 200


@bp.route("/<int:request_id>", methods=["DELETE"])
@api_permiso_requerido("request_destroy")
def api_eliminar_pedido(request_id: int):
    """DELETE /api/requests/<id> - Elimina un pedido en estado confirmado."""
    sector_id = _sector_del_usuario()
    if sector_id is None:
        return errors.forbidden()

    _, mensaje_error, status, detalles_error = request_service.eliminar_pedido(
        pedido_id=request_id,
        sector_id=sector_id,
    )
    if mensaje_error:
        return _responder_error(mensaje_error, status, details=detalles_error)

    current_app.logger.info("Usuario %s eliminó el pedido %s.", g.usuario.id, request_id)

    if request.args.get("mensaje", "").lower() in ("1", "true", "si"):
        return jsonify({"message": "Pedido eliminado exitosamente"}), 200
    return "", 204