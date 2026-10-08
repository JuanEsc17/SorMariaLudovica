from flask import Blueprint, request, jsonify, g
from src.core.validators import request_validator
from src.core.services import request_service

bp = Blueprint("api_requests", __name__, url_prefix="/api/requests")

@bp.get("")
@token_required                      # tu decorador de autenticación
@role_required("Jefe de Servicio")   # tu decorador de rol
def list_requests():
    filters, errors = request_validator.validar_filtros_listado(request.args)  # módulo de validación aparte
    if errors:
        return jsonify({"error": "Datos inválidos", "detalles": errors}), 400

    result = request_service.list_requests(
        sector_id=g.current_user.sector_id,   # ← del jefe del servicio autenticado, FALTA EL AUTH
        filters=filters,
    )
    return jsonify(result), 200