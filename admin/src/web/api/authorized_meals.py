"""Endpoints de la API para consultar comidas autorizadas."""
from flask import Blueprint, current_app, g, jsonify, request

from src.core.models.DetallePedido import TipoComidaEnum
from src.core.services import comidas_autorizadas_service as service
from src.core.services.ajuste_service import AjusteService
from src.web.handlers import errors
from src.web.decorators.auth import SERVICIO_ALIMENTACION, api_permiso_requerido
from src.web.helpers.csv_export import respuesta_csv
from src.web.validators.authorized_meals import (validar_fecha_persona, validar_filtros,
                                                 validar_formato)
from datetime import date


bp = Blueprint("authorized_meals", __name__)
ENCABEZADOS_CSV = ["Fecha", "Apellido y nombre", "DNI", "Sector",
                   "Desayuno", "Almuerzo", "Merienda", "Cena", "Tipo de menú"]
TEXTO_ESTADO = {
    "pendiente": "Pendiente",
    "entregada": "Entregada",
    "no_autorizada": "No autorizada",
}
def _fila_csv(item):
    """Convierte una persona agrupada en una fila del CSV."""
    persona = item["persona"]
    return [
        date.fromisoformat(item["fecha"]).strftime("%d/%m/%Y"), #devuelve fecha en el csv  xq sino no sabes de que dia es cada fila 
        f"{persona['apellido']}, {persona['nombre']}",
        persona["dni"],
        item["sector"],
        *[TEXTO_ESTADO[item["comidas"][tipo.value]] for tipo in TipoComidaEnum],
        item["tipo_menu"],
    ]
@bp.route("/", strict_slashes=False)
@api_permiso_requerido("authorized_meal_index")
def listar_comidas_autorizadas():
    """
    GET /api/authorized-meals - Personas con comidas autorizadas y su estado.

    Query params (opcionales, combinables):
        - fecha: YYYY-MM-DD (por defecto hoy)
        - dni, nombre (nombre o apellido), sector_id, tipo_comida
        - page: número de página (por defecto 1)
        - formato: json (por defecto) | csv
          Con csv: fecha_desde y fecha_hasta obligatorios, sin paginación,
          solo rol Servicio de Alimentación.

    Respuesta:
        - 200 con totales e items (una persona por día con el estado de cada comida).
        - 400 si algún filtro, el formato o el rango es inválido.
        - 403 si pide CSV un usuario sin rol Servicio de Alimentación.
    """
    formato, error = validar_formato(request.args)
    if error:
        return errors.bad_request(description="Formato inválido.", details={"formato": error})

    exportar = formato == "csv"
    if exportar and g.usuario.rol.nombre != SERVICIO_ALIMENTACION:
        current_app.logger.warning("Usuario %s intentó exportar sin rol permitido", g.usuario.id)
        return errors.forbidden()

    filtros, errores_validacion = validar_filtros(request.args, exportar=exportar)
    if errores_validacion:
        current_app.logger.info("Filtros inválidos en %s: %s", request.path, errores_validacion)
        return errors.bad_request(description="Filtros de búsqueda inválidos.",
                                  details=errores_validacion)

    page = filtros.pop("page", 1)
    filas = service.buscar_comidas_autorizadas(**filtros)
    personas = service.agrupar_por_persona(filas)
    current_app.logger.info("Usuario %s consultó comidas autorizadas (%s personas)",
                            g.usuario.id, len(personas))

    if exportar:
        nombre = f"comidas_autorizadas_{filtros['fecha_desde']}_{filtros['fecha_hasta']}.csv"
        return respuesta_csv(nombre, ENCABEZADOS_CSV, [_fila_csv(p) for p in personas])

    per_page = AjusteService.items_por_pagina()
    items, total, pages = service.paginar(personas, page, per_page)
    filtros_respuesta = {
        clave: valor.isoformat() if hasattr(valor, "isoformat") else getattr(valor, "value", valor)
        for clave, valor in filtros.items()
    }
    return jsonify({
        "filtros": filtros_respuesta,
        **service.resumir(filas),
        "items": items,
        "total": total,
        "page": page,
        "pages": pages,
        "per_page": per_page,
    }), 200


@bp.route("/<int:person_id>")
@api_permiso_requerido("authorized_meal_show")
def comidas_autorizadas_persona(person_id):
    """
    GET /api/authorized-meals/<person_id> - Comidas autorizadas de una persona.

    Path params:
        - person_id: id de la persona (personal)
    Query params:
        - fecha: YYYY-MM-DD (por defecto, la fecha actual)

    Respuesta:
        - Persona, totales y comidas autorizadas de ese día con su estado de entrega.
        - 404 si la persona no existe; 400 si la fecha es inválida.
    """
    persona = service.obtener_persona(person_id)
    if not persona:
        current_app.logger.info("Persona %s no encontrada", person_id)
        return errors.not_found()

    fecha, errores_validacion = validar_fecha_persona(request.args)
    if errores_validacion:
        current_app.logger.info("Fecha inválida en %s: %s", request.path, errores_validacion)
        return errors.bad_request(description="Fecha inválida.", details=errores_validacion)

    filas = service.comidas_autorizadas_de_persona(person_id, fecha)

    current_app.logger.info(
        "Usuario %s consultó comidas autorizadas de persona %s (%s resultados)",
        g.usuario.id, person_id, len(filas)
    )

    return jsonify({
        "persona": service.serializar_persona(persona),
        "fecha": fecha.isoformat(),
        **service.resumir(filas),
        "comidas": [service.serializar_comida(d, e) for d, e in filas],
                "estados": (service.agrupar_por_persona(filas)[0]["comidas"]
                    if filas else service.estados_vacios()),
    }), 200
