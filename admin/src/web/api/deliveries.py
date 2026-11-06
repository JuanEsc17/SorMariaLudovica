"""Endpoints de la API para registrar y consultar entregas de comidas."""
from datetime import date

from flask import Blueprint, current_app, g, jsonify, request

from src.core.services.entrega_service import EntregaService
# para proteger los endpoints de la API
from src.web.decorators.auth import SECTOR_COMEDOR, api_permiso_requerido
from src.web.handlers import errors
# de validacion y serializacion de entregas
from src.web.validators.deliveries import (validar_filtros_listado,
                                            validar_nueva_entrega,
                                            validar_filtros_resumen)

bp = Blueprint("deliveries", __name__)


@bp.route("/", methods=["GET"], strict_slashes=False)
# para el endpoint GET /api/deliveries
@api_permiso_requerido("delivery_index")
def listar_entregas():
    """
    GET /api/deliveries - Lista entregas registradas.

    Query params (opcionales): fecha (YYYY-MM-DD), sector_id, tipo_comida, page.
    Sector Comedor: si no envía fecha, ve las del día (turno en curso).

    Respuesta: {"items", "total", "page", "pages", "per_page"}.
    """
    fecha_por_defecto = date.today() if g.usuario.rol.nombre == SECTOR_COMEDOR else None
    filtros, paginacion, errores_validacion = validar_filtros_listado(
        request.args, fecha_por_defecto)
    if errores_validacion:
        current_app.logger.info("Filtros inválidos en %s: %s", request.path, errores_validacion)
        return errors.bad_request(description="Filtros de búsqueda inválidos.",
                                  details=errores_validacion)

    entregas, total, per_page = EntregaService.listar_entregas(**filtros, **paginacion)
    pages = (total + per_page - 1) // per_page if total else 1

    current_app.logger.info("Usuario %s listó entregas %s (%s en total)",
                            g.usuario.id, filtros, total)
    return jsonify({
        "items": [EntregaService.serializar_entrega(e) for e in entregas],
        "total": total,
        "page": paginacion["page"],
        "pages": pages,
        "per_page": per_page,
    }), 200


@bp.route("/", methods=["POST"], strict_slashes=False)
# para el endpoint POST /api/deliveries
@api_permiso_requerido("delivery_new")
def registrar_entrega():
    """
    POST /api/deliveries - Registra la entrega de una comida a una o varias personas.

    Body JSON:
        - tipo_comida: desayuno | almuerzo | merienda | cena
        - responsable_id: id de personal que retira
        - responsable_tercero: {dni.nombre,apellido} si retira un tercero
        - personas: lista de ids de personal incluidos en el retiro
        El responsable es obligatorio si hay mas de una persona; sino con una esa es la responsable

    Si el responsable es un tercero, se debe proporcionar su información (DNI, nombre y apellido).
    El tipo de menú se toma de la solicitud de comida de cada persona; se ignora si se envía
    La fecha, la hora y el usuario los completa el servidor.

    Respuesta:
        - 201 con la entrega registrada.
        - 400 si los datos son inválidos, 
        falta el responsable en un retiro de varias personas,
        el dni de un tercero no es válido  o pertenece a personal registrado,
        o alguna persona no tiene autorización vigente.
        - 409 si alguna persona ya retiró esa comida.
    """
    datos, errores_validacion = validar_nueva_entrega(request.get_json(silent=True))
    if errores_validacion:
        current_app.logger.info("Datos inválidos en %s: %s", request.path, errores_validacion)
        return errors.bad_request(
            description="Datos de la entrega inválidos.",
            details=errores_validacion)

    entrega, mensaje_error, status = EntregaService.registrar_entrega(
        usuario_id=g.usuario.id,
        tipo_comida=datos["tipo_comida"],
        personas_ids=datos["personas"],
        responsable_id=datos.get("responsable_id"),
        tercero=datos.get("responsable_tercero")
    )

    if mensaje_error:
        current_app.logger.info("Entrega rechazada (%s): %s", status, mensaje_error)
        if status == 409:
            return errors.conflict(description=mensaje_error)
        return errors.bad_request(description=mensaje_error)

    current_app.logger.info("Usuario %s registró la entrega %s", g.usuario.id, entrega.id)
    return jsonify(EntregaService.serializar_entrega(entrega, completo=True)), 201


@bp.route("/<int:delivery_id>", methods=["GET"])
# para el endpoint GET /api/deliveries/<id>
@api_permiso_requerido("delivery_show")
def obtener_entrega(delivery_id):
    """
    GET /api/deliveries/<delivery_id> - Detalle completo de una entrega.

    Respuesta:
        - 200 con la entrega, el responsable y cada persona incluida (menú, sector, condición).
        - 404 si la entrega no existe.
    """
    entrega = EntregaService.obtener_entrega(delivery_id)
    if not entrega:
        current_app.logger.info("Entrega %s no encontrada", delivery_id)
        return errors.not_found()

    current_app.logger.info("Usuario %s consultó la entrega %s", g.usuario.id, delivery_id)

    return jsonify(EntregaService.serializar_entrega(entrega, completo=True)), 200


@bp.route("/summary", methods=["GET"])
# para el endpoint GET /api/deliveries/summary
@api_permiso_requerido("delivery_summary")
def resumen_entregas():
    """
    GET /api/deliveries/summary - Totales autorizados vs. entregados.

    Query params (opcionales): fecha (YYYY-MM-DD, por defecto hoy), tipo_comida, sector_id.

    Respuesta:
        - 200 con totales generales y discriminados por comida y tipo de menú.
        - 400 si algún filtro es inválido.
    """
    filtros, errores_validacion = validar_filtros_resumen(request.args)
    if errores_validacion:
        current_app.logger.info("Filtros inválidos en %s: %s", request.path, errores_validacion)
        return errors.bad_request(description="Filtros del resumen inválidos.",
                                 details=errores_validacion)

    resumen = EntregaService.resumen_entregas(**filtros)
    current_app.logger.info("Usuario %s consultó el resumen de entregas %s",
                             g.usuario.id, filtros)

    return jsonify({
        "filtros": {
            "fecha": filtros["fecha"].isoformat(),
            "tipo_comida": filtros["tipo_comida"].value if "tipo_comida" in filtros else None,
            "sector_id": filtros.get("sector_id"),
        },
        **resumen,
    }), 200
