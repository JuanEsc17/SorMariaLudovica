from flask import Blueprint, request, jsonify, session
from src.core.services.cupo_service import CupoService
from src.core.database import db
from src.core.models.Usuario import Usuario
from src.core.models.DetallePedido import TipoComidaEnum

bp = Blueprint("cupos", __name__)


def _obtener_usuario_actual():
    """Auxiliar para obtener el usuario autenticado desde la sesión."""
    usuario_id = session.get("user_id")
    if not usuario_id:
        return None
    return db.session.get(Usuario, usuario_id)


@bp.route("", methods=["GET"])
def listar_cupos():
    """
    GET /api/cupos — Listar cupos.
    - Servicio de Alimentación / Sector Comedor: Ven todos los cupos.
    - Jefe de Servicio: Solo consulta el cupo de su propio sector.
    """
    usuario = _obtener_usuario_actual()
    if not usuario or not usuario.activo:
        return jsonify({"error": "No autenticado"}), 401

    sector_param = request.args.get("sector", type=int)
    tipo_comida_param = request.args.get("tipo_comida")

    # Regla para Jefe de Servicio: limitar a su sector
    if usuario.rol.nombre == "Jefe de Servicio":
        if sector_param and sector_param != usuario.sector_id:
            return jsonify({"error": "No tiene permisos para consultar cupos de otro sector"}), 403
        sector_param = usuario.sector_id

    cupos = CupoService.obtener_cupos(sector_id=sector_param, tipo_comida=tipo_comida_param)

    return jsonify([{
        "id": c.id_cupo,
        "sector_id": c.sector_id,
        "sector_nombre": c.sector.nombre if c.sector else None,
        "tipo_comida": c.tipo_comida.value if hasattr(c.tipo_comida, "value") else str(c.tipo_comida),  # Convertir Enum a string para la respuesta
        "cantidad": c.cantidad
    } for c in cupos]), 200


@bp.route("/<int:id_cupo>", methods=["GET"])
def obtener_cupo(id_cupo):
    """GET /api/cupos/{id_cupo} — Obtener un cupo específico."""
    usuario = _obtener_usuario_actual()
    if not usuario or not usuario.activo:
        return jsonify({"error": "No autenticado"}), 401

    cupo = CupoService.obtener_cupo_por_id(id_cupo)
    if not cupo:
        return jsonify({"error": "Cupo no encontrado"}), 404

    # Regla para Jefe de Servicio
    if usuario.rol.nombre == "Jefe de Servicio" and cupo.sector_id != usuario.sector_id:
        return jsonify({"error": "No tiene permisos para ver este cupo"}), 403

    return jsonify({
        "id": cupo.id_cupo,
        "sector_id": cupo.sector_id,
        "sector_nombre": cupo.sector.nombre if cupo.sector else None,
        "tipo_comida": cupo.tipo_comida.value if hasattr(cupo.tipo_comida, "value") else str(cupo.tipo_comida),  # Convertir Enum a string para la respuesta
        "cantidad": cupo.cantidad
    }), 200


@bp.route("", methods=["POST"])
def crear_cupo():
    """POST /api/cupos — Crear un nuevo cupo (Servicio de Alimentación / Admin)."""
    usuario = _obtener_usuario_actual()
    if not usuario or not usuario.activo:
        return jsonify({"error": "No autenticado"}), 401

    if usuario.rol.nombre not in ["Servicio de Alimentación", "Administrador"]:
        return jsonify({"error": "No posee permisos para crear cupos"}), 403

    data = request.get_json() or {}
    sector_id = data.get("sector_id")
    tipo_comida_str = data.get("tipo_comida")
    cantidad = data.get("cantidad")

    if not sector_id or not tipo_comida_str or cantidad is None:
        return jsonify({"error": "Faltan datos obligatorios (sector_id, tipo_comida, cantidad)"}), 400

    # Validar y convertir el string al objeto Enum requerido por Cupo.py
    try:
        tipo_comida_enum = TipoComidaEnum(tipo_comida_str.lower()) if tipo_comida_str else None
    except ValueError:
        return jsonify({
            "error": f"Tipo de comida '{tipo_comida_str}' no es válido. Opciones: desayuno, almuerzo, merienda, cena"
        }), 400

    cupo, error = CupoService.crear_cupo(sector_id, tipo_comida_enum, cantidad)

    if error:
        return jsonify({"error": error}), 400

    return jsonify({
        "mensaje": "Cupo creado exitosamente",
        "cupo": {
            "id": cupo.id_cupo,
            "sector_id": cupo.sector_id,
            "tipo_comida": cupo.tipo_comida.value if hasattr(cupo.tipo_comida, "value") else str(cupo.tipo_comida),  # Convertir Enum a string para la respuesta
            "cantidad": cupo.cantidad
        }
    }), 201


@bp.route("/<int:id_cupo>", methods=["PUT"])
def actualizar_cupo(id_cupo):
    """PUT /api/cupos/{id_cupo} — Modificar un cupo existente."""
    usuario = _obtener_usuario_actual()
    if not usuario or not usuario.activo:
        return jsonify({"error": "No autenticado"}), 401

    if usuario.rol.nombre not in ["Servicio de Alimentación", "Administrador"]:
        return jsonify({"error": "No posee permisos para modificar cupos"}), 403

    data = request.get_json() or {}
    sector_id = data.get("sector_id")
    tipo_comida_str = data.get("tipo_comida")
    cantidad = data.get("cantidad")

    # Validar y convertir el string al objeto Enum requerido por Cupo.py
    try:
        tipo_comida_enum = TipoComidaEnum(tipo_comida_str.lower()) if tipo_comida_str else None
    except ValueError:
        return jsonify({
            "error": f"Tipo de comida '{tipo_comida_str}' no es válido. Opciones: desayuno, almuerzo, merienda, cena"
        }), 400

    cupo, error = CupoService.actualizar_cupo(id_cupo, sector_id, tipo_comida_enum, cantidad)

    if error:
        return jsonify({"error": error}), 400

    return jsonify({
        "mensaje": "Cupo actualizado exitosamente",
        "cupo": {
            "id": cupo.id_cupo,
            "sector_id": cupo.sector_id,
            "tipo_comida": cupo.tipo_comida.value if hasattr(cupo.tipo_comida, "value") else str(cupo.tipo_comida),  # Convertir Enum a string para la respuesta
            "cantidad": cupo.cantidad
        }
    }), 200