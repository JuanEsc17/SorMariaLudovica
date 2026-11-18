"""Endpoints de la API para los resúmenes de pedidos, autorizaciones y entregas."""
from flask import Blueprint, current_app, g, jsonify, request

from src.core.services import resumen_service

from src.web.decorators.auth import JEFE_SERVICIO, SERVICIO_ALIMENTACION, api_permiso_requerido
from src.web.helpers.csv_export import respuesta_csv
from src.web.validators.authorized_meals import validar_formato
from src.web.handlers import errors
from src.web.validators.summaries import validar_filtros_resumen

import re
from datetime import date

bp = Blueprint("summaries", __name__)

def _validar_formato_y_rol():
    """
    Valida `formato` y, si es csv, que el usuario sea Servicio de Alimentación.

    Returns:
        Tupla (exportar, respuesta_error). Si no hay error, respuesta_error es None.
    """
    formato, error = validar_formato(request.args)
    if error:
        return False, errors.bad_request(description="Formato inválido.",
                                         details={"formato": error})
    exportar = formato == "csv"
    if exportar and g.usuario.rol.nombre != SERVICIO_ALIMENTACION:
        current_app.logger.warning("Usuario %s intentó exportar sin rol permitido", g.usuario.id)
        return exportar, errors.forbidden()
    return exportar, None


def _csv_resumen(nombre, metricas, grupos, totales, filtros, encabezados=None):
    """Arma el CSV del resumen: una fila por grupo y al final los totales por condición."""
    def valores(fila):
        if len(metricas) == 3:
            p, a, e = fila[metricas[0]], fila[metricas[1]], fila[metricas[2]]
            return [p, a, p - a, e, a - e]
        lista = [fila[m] for m in metricas]
        if len(metricas) == 2:
            lista.append(lista[0] - lista[1])  # diferencia, igual que en el JSON
        return lista

    if encabezados is None:
        encabezados = ["Grupo"] + [m.capitalize() for m in metricas]
        if len(metricas) == 2:
            encabezados.append("Diferencia")

    filas = []
    for grupo in grupos:
        etiqueta = grupo["grupo"]
        if isinstance(etiqueta, dict):  # sector o menú vienen como {"id", "nombre"}
            etiqueta = etiqueta["nombre"]
        elif isinstance(etiqueta, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", etiqueta):
            etiqueta = date.fromisoformat(etiqueta).strftime("%d/%m/%Y")  # día o semana
        filas.append([etiqueta] + valores(grupo))
    filas.append(["Total regular"] + valores(totales["regular"]))
    filas.append(["Total excepción"] + valores(totales["excepcion"]))
    filas.append(["Total residentes"] + valores(totales["residentes"]))
    filas.append(["Total general"] + valores(totales["total"]))

    archivo = f"resumen_{nombre}_{filtros['fecha_desde']}_{filtros['fecha_hasta']}.csv"
    return respuesta_csv(archivo, encabezados, filas)


def _preparar_resumen():
    """Valida formato, rol exportador y filtros comunes para los endpoints de resumen."""
    exportar, error = _validar_formato_y_rol()
    if error:
        return False, None, error
    filtros, errores_validacion = validar_filtros_resumen(request.args, exportar=exportar)
    if errores_validacion:
        current_app.logger.info("Filtros inválidos en %s: %s", request.path, errores_validacion)
        return exportar, None, errors.bad_request(
            description="Filtros del resumen inválidos.",
            details=errores_validacion,
        )
    return exportar, filtros, None

def _filtros_respuesta(filtros):
    """Convierte los filtros validados en valores serializables a JSON."""
    return {
        clave: valor.isoformat() if hasattr(valor, "isoformat") else getattr(valor, "value", valor)
        for clave, valor in filtros.items()
    }


@bp.route("/requests", methods=["GET"])
@api_permiso_requerido("summary_request")
def resumen_pedidos():
    # para el endpoint GET /api/summaries/requests
    """
    GET /api/summaries/requests - Totales de comidas pedidas.

    Query params (opcionales): fecha_desde, fecha_hasta, sector_id, tipo_comida,
    tipo_menu_id, agrupar_por (dia | semana | mes | sector | comida | menu).

    El Jefe de Servicio solo ve su propio sector (lo fuerza el backend).

    Respuesta:
        - 200 con el total y los grupos.
        - 400 si algún filtro es inválido.
        - 403 si un Jefe de Servicio pide otro sector.
    """
    exportar, error = _validar_formato_y_rol()
    if error:
        return error
    filtros, errores_validacion = validar_filtros_resumen(request.args, exportar=exportar)
    if errores_validacion:
        current_app.logger.info("Filtros inválidos en %s: %s", request.path, errores_validacion)
        return errors.bad_request(description="Filtros del resumen inválidos.",
                                  details=errores_validacion)

    if g.usuario.rol.nombre == JEFE_SERVICIO:
        if (g.usuario.sector_id is None
                or filtros.get("sector_id") not in (None, g.usuario.sector_id)):
            current_app.logger.warning("Jefe %s pidió el resumen de otro sector",
                                        g.usuario.id)
            return errors.forbidden()
        filtros["sector_id"] = g.usuario.sector_id

    grupos = resumen_service.resumen(**filtros)
    totales = resumen_service.totales_por_condicion(**filtros)

    current_app.logger.info("Usuario %s consultó el resumen de pedidos %s", g.usuario.id, filtros)

    if exportar:
        return _csv_resumen("pedidos", ["pedidas"], grupos, totales, filtros)

    return jsonify({
        "filtros": _filtros_respuesta(filtros),
        "total_pedidas": sum(grupo["pedidas"] for grupo in grupos),
        "grupos": [{"grupo": grupo["grupo"], "pedidas": grupo["pedidas"]} for grupo in grupos],
        "totales_por_condicion": totales,
    }), 200


@bp.route("/authorizations", methods=["GET"])
@api_permiso_requerido("summary_authorization")
def resumen_autorizaciones():
    """
    GET /api/summaries/authorizations - Totales pedidos vs. autorizados.

    Query params: los mismos que /api/summaries/requests.
    La diferencia incluye las líneas pendientes de revisión y las no autorizadas.

    Respuesta:
        - 200 con totales y grupos (pedidas, autorizadas, diferencia).
        - 400 si algún filtro es inválido.
    """
    exportar, error = _validar_formato_y_rol()
    if error:
        return error
    filtros, errores_validacion = validar_filtros_resumen(request.args, exportar=exportar)
    if errores_validacion:
        current_app.logger.info("Filtros inválidos en %s: %s", request.path, errores_validacion)
        return errors.bad_request(description="Filtros del resumen inválidos.",
                                  details=errores_validacion)
    
    grupos = resumen_service.resumen(**filtros)
    totales = resumen_service.totales_por_condicion(**filtros)

    current_app.logger.info("Usuario %s consultó el resumen de autorizaciones %s",
                             g.usuario.id, filtros)

    total_pedidas = sum(grupo["pedidas"] for grupo in grupos)
    total_autorizadas = sum(grupo["autorizadas"] for grupo in grupos)
    if exportar:
        return _csv_resumen("autorizaciones", ["pedidas", "autorizadas"], grupos, totales, filtros)

    return jsonify({
        "filtros": _filtros_respuesta(filtros),
        "total_pedidas": total_pedidas,
        "total_autorizadas": total_autorizadas,
        "diferencia": total_pedidas - total_autorizadas,
        "grupos": [
            {
                "grupo": grupo["grupo"],
                "pedidas": grupo["pedidas"],
                "autorizadas": grupo["autorizadas"],
                "diferencia": grupo["pedidas"] - grupo["autorizadas"],
            }
            for grupo in grupos
        ],
        "totales_por_condicion": totales,
    }), 200


@bp.route("/deliveries", methods=["GET"])
@api_permiso_requerido("summary_delivery")
def resumen_entregas():
    # para el endpoint GET /api/summaries/deliveries
    """
    GET /api/summaries/deliveries - Totales autorizados vs. entregados.

    Query params: los mismos que /api/summaries/requests.

    Respuesta:
        - 200 con totales y grupos (autorizadas, entregadas, diferencia).
        - 400 si algún filtro es inválido.
    """
    exportar, error = _validar_formato_y_rol()
    if error:
        return error
    filtros, errores_validacion = validar_filtros_resumen(request.args, exportar=exportar)

    if errores_validacion:
        current_app.logger.info("Filtros inválidos en %s: %s", request.path, errores_validacion)
        return errors.bad_request(description="Filtros del resumen inválidos.",
                                  details=errores_validacion)

    grupos = resumen_service.resumen(**filtros)
    totales = resumen_service.totales_por_condicion(**filtros)

    current_app.logger.info("Usuario %s consultó el resumen de entregas %s",
                             g.usuario.id, filtros)

    total_autorizadas = sum(grupo["autorizadas"] for grupo in grupos)
    total_entregadas = sum(grupo["entregadas"] for grupo in grupos)

    if exportar:
        return _csv_resumen("entregas", ["autorizadas", "entregadas"], grupos, totales, filtros)

    return jsonify({
        "filtros": _filtros_respuesta(filtros),
        "total_autorizadas": total_autorizadas,
        "total_entregadas": total_entregadas,
        "diferencia": total_autorizadas - total_entregadas,
        "grupos": [
            {
                "grupo": grupo["grupo"],
                "autorizadas": grupo["autorizadas"],
                "entregadas": grupo["entregadas"],
                "diferencia": grupo["autorizadas"] - grupo["entregadas"],
            }
            for grupo in grupos
        ],
        "totales_por_condicion": totales,
    }), 200


@bp.route("/consolidated", methods=["GET"])
@api_permiso_requerido("summary_authorization")
def resumen_consolidado():
    """
    GET /api/summaries/consolidated - Resumen consolidado de pedidos, autorizaciones y entregas.

    Combina en una única respuesta (JSON o CSV) las columnas mostradas en el módulo de Reportes:
    pedidas, autorizadas, no autorizadas/pendientes, entregadas y no retiradas.
    """
    exportar, filtros, error = _preparar_resumen()
    if error:
        return error

    grupos = resumen_service.resumen(**filtros)
    totales = resumen_service.totales_por_condicion(**filtros)

    current_app.logger.info(
        "Usuario %s consultó el resumen consolidado %s", g.usuario.id, filtros
    )

    if exportar:
        encabezados = [
            "Grupo",
            "Pedidas",
            "Autorizadas",
            "No Autorizadas / Pend.",
            "Entregadas",
            "No Retiradas",
        ]
        return _csv_resumen(
            "consolidado",
            ["pedidas", "autorizadas", "entregadas"],
            grupos,
            totales,
            filtros,
            encabezados=encabezados,
        )

    total_pedidas = sum(grupo["pedidas"] for grupo in grupos)
    total_autorizadas = sum(grupo["autorizadas"] for grupo in grupos)
    total_entregadas = sum(grupo["entregadas"] for grupo in grupos)

    return jsonify({
        "filtros": _filtros_respuesta(filtros),
        "total_pedidas": total_pedidas,
        "total_autorizadas": total_autorizadas,
        "diferencia_autorizacion": total_pedidas - total_autorizadas,
        "total_entregadas": total_entregadas,
        "diferencia_entrega": total_autorizadas - total_entregadas,
        "grupos": [
            {
                "grupo": grupo["grupo"],
                "pedidas": grupo["pedidas"],
                "autorizadas": grupo["autorizadas"],
                "no_autorizadas": grupo["pedidas"] - grupo["autorizadas"],
                "entregadas": grupo["entregadas"],
                "no_retiradas": grupo["autorizadas"] - grupo["entregadas"],
            }
            for grupo in grupos
        ],
        "totales_por_condicion": totales,
    }), 200
 