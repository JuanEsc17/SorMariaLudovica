"""Endpoint de verificación de estado (Health Check) para tablets del kiosco de comedor."""
from flask import Blueprint, jsonify, current_app
from sqlalchemy import text
from src.core.database import db

bp = Blueprint("health", __name__)


@bp.get("/")
def health_check():
    """Comprueba la disponibilidad de la API y la conectividad a la base de datos.

    Rol(es): público, sin autenticación.
    Respuesta:
        - 200 OK con {"status": "ok", "database": "connected"} si todo funciona.
        - 503 Service Unavailable si la base de datos no responde.
    """
    try:
        # Validación rápida contra la base de datos
        db.session.execute(text("SELECT 1"))
        return jsonify({
            "status": "ok",
            "database": "connected"
        }), 200
    except Exception as e:
        current_app.logger.error("Health check falló al conectar a la base de datos: %s", e)
        return jsonify({
            "status": "error",
            "database": "disconnected",
            "description": "No se pudo conectar a la base de datos"
        }), 503
        