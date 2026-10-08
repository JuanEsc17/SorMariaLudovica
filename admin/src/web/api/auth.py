# src/web/api/auth.py
from flask import Blueprint, request, jsonify, session
from src.core.services.auth_service import AuthService

bp = Blueprint('api_auth', __name__)

@bp.route('/login', methods=['POST'])
def api_login():
    """POST /api/auth/login - Iniciar sesión."""
    data = request.get_json() or {}
    email = data.get('email')
    password = data.get('password')

    user, error = AuthService.authenticate_user(email, password)

    if error:
        return jsonify({"error": error}), 401

    # Guardar ID de usuario en la sesión del servidor (Flask-Session)
    session['user_id'] = user.id

    return jsonify({
        "message": "Inicio de sesión exitoso",
        "user": {
            "id": user.id,
            "nombre": user.nombre,
            "apellido": user.apellido,
            "email": user.email,
            "rol": user.rol.nombre if user.rol else None,
            "sector_id": user.sector_id
        }
    }), 200


@bp.route('/logout', methods=['POST'])
def api_logout():
    """POST /api/auth/logout - Cerrar sesión."""
    session.clear()
    return jsonify({"message": "Sesión cerrada correctamente"}), 200


@bp.route('/me', methods=['GET'])
def api_me():
    """GET /api/auth/me - Obtener usuario autenticado."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({"error": "No autenticado"}), 401

    # Importar modelo para consultar datos actualizados
    from src.core.models.Usuario import Usuario
    from src.core.database import db

    user = db.session.get(Usuario, user_id)
    if not user or not user.activo:
        session.clear()
        return jsonify({"error": "Usuario inactivo o no encontrado"}), 401

    return jsonify({
        "id": user.id,
        "nombre": user.nombre,
        "apellido": user.apellido,
        "email": user.email,
        "rol": user.rol.nombre if user.rol else None,
        "sector_id": user.sector_id
    }), 200