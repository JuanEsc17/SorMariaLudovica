"""Endpoints de la API para consultar comidas autorizadas."""
from flask import Blueprint, current_app, g, jsonify, request

from src.core.services import comidas_autorizadas_service as service
from src.web.handlers import errors
from src.web.decorators.auth import api_permiso_requerido
from src.web.validators.authorized_meals import validar_fecha_persona, validar_filtros

bp = Blueprint("authorized_meals", __name__)


@bp.route("/", strict_slashes=False)
@api_permiso_requerido("authorized_meal_index")
def listar_comidas_autorizadas():
    """
    GET /api/authorized-meals - Consulta comidas autorizadas.

    Query params (al menos uno, combinables):
        - fecha: YYYY-MM-DD
        - dni: DNI de la persona
        - nombre: nombre o apellido (búsqueda parcial)
        - sector_id: id del sector
        - tipo_comida: desayuno | almuerzo | merienda | cena

    Respuesta:
        - Totales autorizados/entregados/pendientes y listado de comidas,
          indicando si cada una ya fue entregada.
        - 400 si no se envía ningún filtro o alguno es inválido.
    """
    filtros, errores_validacion = validar_filtros(request.args)
    if errores_validacion:
        current_app.logger.info("Filtros inválidos en %s: %s", request.path, errores_validacion)
        return errors.bad_request(description="Filtros de búsqueda inválidos.",
                                   details=errores_validacion)

    filas = service.buscar_comidas_autorizadas(**filtros)
    current_app.logger.info(
        "Usuario %s consultó comidas autorizadas (%s resultados)",
          g.usuario.id, len(filas)
    )

    filtros_respuesta = {
        clave: (valor.isoformat() if clave == "fecha" else getattr(valor, "value", valor))
        for clave, valor in filtros.items()
    }
    return jsonify({
        "filtros": filtros_respuesta,
        **service.resumir(filas),
        "resultados": [service.serializar_comida(d, e) for d, e in filas],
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
    }), 200
