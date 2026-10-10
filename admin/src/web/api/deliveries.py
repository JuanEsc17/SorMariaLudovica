"""Endpoints de la API para registrar y consultar entregas de comidas."""
from datetime import date

from flask import Blueprint, current_app, g, jsonify, request

from src.core.services.entrega_service import EntregaService
from src.web.decorators.auth import SECTOR_COMEDOR, SERVICIO_ALIMENTACION, api_roles_requeridos
from src.web.handlers import errors
from src.web.validators.deliveries import validar_filtros_listado, validar_nueva_entrega


bp = Blueprint("deliveries", __name__)


@bp.route("/", methods=["GET"], strict_slashes=False) #para el endpoint GET /api/deliveries
@api_roles_requeridos(SECTOR_COMEDOR, SERVICIO_ALIMENTACION)
def listar_entregas():
    """
    GET /api/deliveries - Lista entregas registradas.

    Query params (opcionales): fecha (YYYY-MM-DD), sector_id, tipo_comida, page, per_page.
    Sector Comedor: si no envía fecha, ve las del día (turno en curso).

    Respuesta: {"items", "total", "page", "pages", "per_page"}.
    """
    fecha_por_defecto = date.today() if g.usuario.rol.nombre == SECTOR_COMEDOR else None
    filtros, paginacion, errores_validacion = validar_filtros_listado(request.args, fecha_por_defecto)
    if errores_validacion:
        return errors.bad_request("Filtros de búsqueda inválidos.", errores_validacion)

    entregas, total, per_page = EntregaService.listar_entregas(**filtros, **paginacion)
    pages = (total + per_page - 1) // per_page if total else 1

    return jsonify({
        "items": [EntregaService.serializar_entrega(e) for e in entregas],
        "total": total,
        "page": paginacion["page"],
        "pages": pages,
        "per_page": per_page,
    }), 200

@bp.route("/", methods=["POST"], strict_slashes=False) #para el endpoint POST /api/deliveries
@api_roles_requeridos(SECTOR_COMEDOR)
def registrar_entrega():
    """
    POST /api/deliveries - Registra la entrega de una comida a una o varias personas.

    Body JSON:
        - tipo_comida: desayuno | almuerzo | merienda | cena
        - responsable_id: id de personal que retira
        - personas: lista de ids de personal incluidos en el retiro

    La fecha, la hora y el usuario los completa el servidor.

    Respuesta:
        - 201 con la entrega registrada.
        - 400 si los datos son inválidos o alguna persona no tiene autorización vigente.
        - 409 si alguna persona ya retiró esa comida.
    """
    datos, errores_validacion = validar_nueva_entrega(request.get_json(silent=True))
    if errores_validacion:
        return errors.bad_request("Datos de la entrega inválidos.", errores_validacion)

    entrega, mensaje_error, status = EntregaService.registrar_entrega(
        usuario_id=g.usuario.id,
        tipo_comida=datos["tipo_comida"],
        personas_ids=datos["personas"],
        responsable_id=datos["responsable_id"],
    )

    if mensaje_error:
        current_app.logger.info("Entrega rechazada (%s): %s", status, mensaje_error)
        if status == 409:
            return errors.conflict(mensaje_error)
        return errors.bad_request(mensaje_error)

    current_app.logger.info("Usuario %s registró la entrega %s", g.usuario.id, entrega.id)
    return jsonify(EntregaService.serializar_entrega(entrega, completo=True)), 201


@bp.route("/<int:delivery_id>", methods=["GET"]) #para el endpoint GET /api/deliveries/<id>
@api_roles_requeridos(SECTOR_COMEDOR, SERVICIO_ALIMENTACION)
def obtener_entrega(delivery_id):
    """
    GET /api/deliveries/<delivery_id> - Detalle completo de una entrega.

    Respuesta:
        - 200 con la entrega, el responsable y cada persona incluida (menú, sector, condición).
        - 404 si la entrega no existe.
    """
    entrega = EntregaService.obtener_entrega(delivery_id)
    if not entrega:
        return errors.not_found()

    return jsonify(EntregaService.serializar_entrega(entrega, completo=True)), 200
