# src/web/api/cupos.py
"""Endpoints de gestión de cupos por sector y comida (rol Servicio de Alimentación)."""
from flask import Blueprint, request, jsonify, g, current_app
from src.core.services.cupo_service import CupoService, MAX_POR_PAGINA
from src.core.models.DetallePedido import TipoComidaEnum
from src.web.decorators.auth import api_permiso_requerido

bp = Blueprint("cupos", __name__)


def _leer_json():
    """Comprueba que el cuerpo de la petición sea un objeto JSON."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


def _serializar_cupo(cupo):
    """Convierte un cupo en un diccionario apto para JSON."""
    return {
        "id": cupo.id,
        "sector_id": cupo.sector_id,
        "sector_nombre": cupo.sector.nombre if cupo.sector else None,
        "tipo_comida": cupo.tipo_comida.value,
        "cantidad": cupo.cantidad,
        "fecha_creacion": (
            cupo.fecha_creacion.isoformat()
            if cupo.fecha_creacion else None
        ),
        "fecha_modificacion": (
            cupo.fecha_modificacion.isoformat()
            if cupo.fecha_modificacion else None
        ),
    }


def _tipo_comida_desde_json(valor):
    """Convierte una cadena válida en TipoComidaEnum."""
    if not isinstance(valor, str):
        return None

    try:
        return TipoComidaEnum(valor.strip().lower())
    except ValueError:
        return None


def _validar_entero_positivo(valor):
    """Indica si el valor es un entero positivo."""
    return type(valor) is int and valor > 0


def _sector_propio_obligatorio(usuario):
    """Comprueba que un Jefe de Servicio tenga un sector asignado."""
    if usuario.rol.nombre == "Jefe de Servicio":
        return usuario.sector_id
    return None


@bp.route("", methods=["GET"])
@api_permiso_requerido("cupo_index")
def listar_cupos():
    """Lista todos los cupos con filtros opcionales."""
    usuario = g.usuario
    current_app.logger.info(
        "Usuario %s consultó el listado de cupos.",
        usuario.id,
    )

    sector_propio = _sector_propio_obligatorio(usuario)
    if usuario.rol.nombre == "Jefe de Servicio":
        if sector_propio is None:
            current_app.logger.warning(
                "Usuario %s intentó consultar cupos sin tener un sector asignado.",
                usuario.id,
            )
            return jsonify({"error": "El usuario no tiene un sector asignado."}), 403

    sector_raw = request.args.get("sector") or request.args.get("sector_id")
    tipo_raw = request.args.get("tipo_comida") or request.args.get("comida")

    if sector_raw is not None:
        try:
            sector_id = int(sector_raw)
            if sector_id <= 0:
                raise ValueError
        except (ValueError, TypeError):
            return jsonify({"error": "sector debe ser un entero positivo."}), 400
    else:
        sector_id = None

    tipo_comida = None
    if tipo_raw:
        tipo_comida = _tipo_comida_desde_json(tipo_raw)
        if tipo_comida is None:
            return jsonify({
                "error": "El tipo de comida no es válido, tipo_comida debe ser desayuno, almuerzo, merienda o cena."
            }), 400

    if usuario.rol.nombre == "Jefe de Servicio":
        if sector_id is not None and sector_id != sector_propio:
            current_app.logger.warning(
                "Usuario %s intentó consultar cupos del sector %s sin autorización.",
                usuario.id,
                sector_id,
            )
            return jsonify({
                "error": "No tiene permisos para consultar cupos de otro sector."
            }), 403
        sector_id = sector_propio

    cupos = CupoService.obtener_cupos(
        sector_id=sector_id,
        tipo_comida=tipo_comida,
    )

    return jsonify([
        _serializar_cupo(cupo)
        for cupo in cupos
    ]), 200


@bp.route("/<int:id_cupo>", methods=["GET"])
@api_permiso_requerido("cupo_show")
def obtener_cupo(id_cupo):
    """Obtiene un cupo por ID respetando los permisos del usuario."""
    usuario = g.usuario

    current_app.logger.info(
        "Usuario %s consultó el cupo %s.",
        usuario.id,
        id_cupo,
    )

    cupo = CupoService.obtener_cupo_por_id(id_cupo)
    if not cupo:
        return jsonify({"error": "Cupo no encontrado."}), 404

    if usuario.rol.nombre == "Jefe de Servicio":
        if usuario.sector_id is None or cupo.sector_id != usuario.sector_id:
            current_app.logger.warning(
                "Usuario %s intentó consultar el cupo %s sin autorización.",
                usuario.id,
                id_cupo,
            )
            return jsonify({
                "error": "No tiene permisos para consultar este cupo."
            }), 403

    return jsonify(_serializar_cupo(cupo)), 200


@bp.route("", methods=["POST"])
@api_permiso_requerido("cupo_new")
def crear_cupo():
    """Crea un cupo para un sector activo."""
    data = _leer_json()
    if data is None:
        return jsonify({"error": "El cuerpo debe ser un objeto JSON válido."}), 400

    sector_id = data.get("sector_id") if "sector_id" in data else data.get("sector")
    tipo_raw = data.get("tipo_comida") if "tipo_comida" in data else data.get("comida")
    tipo_comida = _tipo_comida_desde_json(tipo_raw)
    cantidad = data.get("cantidad")

    if not _validar_entero_positivo(sector_id):
        return jsonify({"error": "sector_id debe ser un entero positivo."}), 400

    if tipo_comida is None:
        return jsonify({
            "error": "El tipo de comida no es válido, tipo_comida debe ser desayuno, almuerzo, merienda o cena."
        }), 400

    if not _validar_entero_positivo(cantidad):
        return jsonify({"error": "cantidad debe ser un entero mayor que cero."}), 400

    cupo, error, status = CupoService.crear_cupo(
        sector_id, tipo_comida, cantidad
    )

    if error:
        return jsonify({"error": error}), status

    return jsonify({
        "mensaje": "Cupo creado exitosamente.",
        "cupo": _serializar_cupo(cupo),
    }), status


@bp.route("/<int:id_cupo>", methods=["PUT"])
@api_permiso_requerido("cupo_update")
def actualizar_cupo(id_cupo):
    """
    PUT /api/quotas/<id> - Modifica un cupo.
    Validaciones de Etapa 2:
    - 400 si cantidad no es mayor que cero o el sector está inactivo.
    - 404 si el cupo no existe.
    - 409 si ya existe otro cupo para el mismo sector y tipo de comida.
    """
    data = _leer_json()
    if data is None:
        return jsonify({"error": "El cuerpo debe ser un objeto JSON válido."}), 400

    sector_id = data.get("sector_id") if "sector_id" in data else data.get("sector")
    tipo_raw = data.get("tipo_comida") if "tipo_comida" in data else data.get("comida")
    tipo_comida = _tipo_comida_desde_json(tipo_raw)
    cantidad = data.get("cantidad")

    if not _validar_entero_positivo(sector_id):
        return jsonify({"error": "sector_id debe ser un entero positivo."}), 400

    if tipo_comida is None:
        return jsonify({
            "error": "El tipo de comida no es válido, tipo_comida debe ser desayuno, almuerzo, merienda o cena."
        }), 400

    if not _validar_entero_positivo(cantidad):
        return jsonify({"error": "cantidad debe ser un entero mayor que cero."}), 400

    cupo, error, status = CupoService.actualizar_cupo(
        id_cupo, sector_id, tipo_comida, cantidad
    )

    if error:
        return jsonify({"error": error}), status

    return jsonify({
        "mensaje": "Cupo actualizado exitosamente.",
        "cupo": _serializar_cupo(cupo),
    }), status


@bp.route("/<int:id_cupo>", methods=["DELETE"])
@api_permiso_requerido("cupo_destroy")
def eliminar_cupo(id_cupo):
    """Elimina un cupo por ID."""
    cupo = CupoService.obtener_cupo_por_id(id_cupo)
    if cupo is None:
        return jsonify({"error": "El cupo no existe."}), 404

    usuario = g.usuario
    if (
        usuario.rol.nombre == "Jefe de Servicio"
        or usuario.rol.nombre == "Sector Comedor"
    ):
        current_app.logger.warning(
            "Usuario %s, con rol %s, intentó eliminar el cupo %s sin autorización.",
            usuario.id,
            usuario.rol.nombre,
            id_cupo,
        )
        return jsonify({
            "error": "No tiene permisos para eliminar cupos."
        }), 403

    eliminado, error, estado = CupoService.eliminar_cupo(id_cupo)
    if not eliminado:
        return jsonify({"error": error}), estado

    return jsonify({
        "mensaje": "Cupo eliminado correctamente."
    }), 200
