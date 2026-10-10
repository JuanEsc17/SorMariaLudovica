# src/web/api/auth.py
from flask import Blueprint, request, jsonify, session, current_app
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from src.core.services.auth_service import AuthService
from src.core.database import db
from src.core.models.Usuario import Usuario

bp = Blueprint("api_auth", __name__)


def generar_token_acceso(usuario_id: int) -> str:
    """Genera un token firmado con una validez máxima de tiempo."""
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
    return serializer.dumps({"user_id": usuario_id}, salt="api-auth-token")


def obtener_usuario_desde_peticion():
    """
    Soporta autenticación HÍBRIDA:
    1. Intenta leer el token del header 'Authorization: Bearer <token>'
    2. Si no viene, recurre a la cookie de sesión (session['user_id'])
    """
    # 1. Verificar si viene el header Authorization: Bearer <token>
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
        try:
            # Validez del token: 24 horas (86400 segundos)
            data = serializer.loads(token, salt="api-auth-token", max_age=86400)
            return db.session.get(Usuario, data.get("user_id"))
        except (BadSignature, SignatureExpired):
            return None

    # 2. Si no hay header Authorization, verificar la sesión de Flask-Session
    usuario_id = session.get("user_id")
    if usuario_id:
        return db.session.get(Usuario, usuario_id)

    return None


@bp.route("/login", methods=["POST"])
def api_login():
    """POST /api/auth/login - Iniciar sesión."""
    data = request.get_json() or {}
    email = data.get("email")
    password = data.get("password")

    user, error = AuthService.authenticate_user(email, password)

    if error:
        return jsonify({"error": error}), 401

    # Guardar ID de usuario en la sesión del servidor (Flask-Session)
    session["user_id"] = user.id

    # Generar token de acceso para la API REST (Bearer)
    token = generar_token_acceso(user.id)

    return jsonify({
        "message": "Inicio de sesión exitoso",
        "access_token": token,
        "token_type": "Bearer",
        "user": {
            "id": user.id,
            "nombre": user.nombre,
            "apellido": user.apellido,
            "email": user.email,
            "rol": user.rol.nombre if user.rol else None,
            "sector_id": user.sector_id
        }
    }), 200


@bp.route("/logout", methods=["POST"])
def api_logout():
    """POST /api/auth/logout - Cerrar sesión."""
    session.clear()
    return jsonify({"message": "Sesión cerrada correctamente"}), 200


@bp.route("/me", methods=["GET"])
def api_me():
    """GET /api/auth/me - Obtener usuario autenticado via Bearer Token o Sesión."""
    user = obtener_usuario_desde_peticion()

    if not user or not user.activo:
        session.clear()
        return jsonify({"error": "No autenticado o token/sesión inválida"}), 401

    return jsonify({
        "id": user.id,
        "nombre": user.nombre,
        "apellido": user.apellido,
        "email": user.email,
        "rol": user.rol.nombre if user.rol else None,
        "sector": user.sector.nombre if user.sector else None,
        "sector_id": user.sector_id
    }), 200