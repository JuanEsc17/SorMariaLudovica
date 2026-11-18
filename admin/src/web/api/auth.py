# src/web/api/auth.py
from flask import Blueprint, request, jsonify, current_app
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from src.core.services.auth_service import AuthService
from src.core.database import db
from src.core.models.Usuario import Usuario

from datetime import datetime, timedelta
from src.core.services.ajuste_service import AjusteService

bp = Blueprint("api_auth", __name__)

MARGEN_COMEDOR = timedelta(minutes=30)

TOKEN_MAX_AGE_SECONDS = 2 * 60 * 60

TOKEN_MAX_AGE_TOPE_SECONDS = 12 * 60 * 60

ROLES_OPERATIVOS = {
    "Jefe de Servicio",
    "Servicio de Alimentacion",
    "Sector Comedor"
}


def generar_token_acceso(usuario_id: int) -> str:
    """Genera un token firmado con una validez máxima de tiempo."""
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
    return serializer.dumps({"user_id": usuario_id}, salt="api-auth-token")


def obtener_usuario_desde_peticion():
    """
    Obtiene el usuario autenticado a partir del token Bearer en la cabecera 
    Authorization de la petición.
    Devuelve None si no hay token, el token es inválido o el usuario no existe.
    """
    auth_header = request.headers.get("Authorization", "")
    scheme, separator, token = auth_header.partition(" ")
    if scheme.lower() != "bearer" or not separator or not token:
        return None
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
    try:
        data, emitido = serializer.loads(
            token, salt="api-auth-token",
            max_age=TOKEN_MAX_AGE_TOPE_SECONDS,
            return_timestamp=True,
        )
    except (BadSignature, SignatureExpired):
        return None

    usuario = db.session.get(Usuario, data.get("user_id"))
    if not usuario:
        return None

    es_comedor = usuario.rol is not None and usuario.rol.nombre == "Sector Comedor"

    emitido_local = emitido.astimezone().replace(tzinfo=None)   # UTC -> hora local
    vence = None
    if es_comedor:
        vence = _vencimiento_comedor(emitido_local)
    if vence is None:
        vence = emitido_local + timedelta(seconds=TOKEN_MAX_AGE_SECONDS)

    if datetime.now() > vence:
        current_app.logger.warning("Token vencido para el usuario %s.", usuario.id)
        return None
    return usuario


@bp.route("/login", methods=["POST"])
def api_login():
    """POST /api/auth/login - Iniciar sesión."""
    data = request.get_json() or {}
    email = data.get("email")
    password = data.get("password")

    user, error = AuthService.authenticate_user(email, password)

    if error:
        return jsonify({"error": error}), 401

    nombre_rol = user.rol.nombre if user.rol else None
    if nombre_rol not in ROLES_OPERATIVOS:
        return jsonify({
            "error": "Acceso denegado. Los usuarios con rol Administrador deben acceder desde el panel de administración."
        }), 403

    # Generar token de acceso para la API REST (Bearer)
    token = generar_token_acceso(user.id)

    return jsonify({
        "message": "Inicio de sesion exitoso",
        "access_token": token,
        "token_type": "Bearer",
        "user": {
            "id": user.id,
            "nombre": user.nombre,
            "apellido": user.apellido,
            "email": user.email,
            "rol": user.rol.nombre if user.rol else None,
            "sector": user.sector.nombre if user.sector else None,
            "sector_id": user.sector_id
        }
    }), 200


@bp.route("/logout", methods=["POST"])
def api_logout():
    """POST /api/auth/logout - Cerrar sesión en el cliente."""
    current_app.logger.info(
        "Solicitud de cierre de sesión de la API recibida."
    )

    return jsonify({
        "message": "Cierre de sesión exitoso. Elimine el token de acceso."
    }), 200


@bp.route("/me", methods=["GET"])
def api_me():
    """GET /api/auth/me - Obtener usuario autenticado via Bearer Token."""
    user = obtener_usuario_desde_peticion()

    if not user or not user.activo:
        current_app.logger.warning(
            "Acceso no autenticado o con token inválido a /api/auth/me."
        )
        return jsonify({"error": "No autenticado o token inválido"}), 401

    return jsonify({
        "id": user.id,
        "nombre": user.nombre,
        "apellido": user.apellido,
        "email": user.email,
        "rol": user.rol.nombre if user.rol else None,
        "sector": user.sector.nombre if user.sector else None,
        "sector_id": user.sector_id
    }), 200


@bp.route("/google", methods=["POST"])
def api_login_google():
    """POST /api/auth/google - Iniciar sesión con Google."""
    data = request.get_json(silent=True) or {}
    token_google = data.get("id_token")

    user, error, status_code = AuthService.authenticate_google(token_google)

    if error:
        return jsonify({"error": error}), status_code

    token = generar_token_acceso(user.id)

    return jsonify({
        "message": "Inicio de sesion exitoso",
        "access_token": token,
        "token_type": "Bearer",
        "user": {
            "id": user.id,
            "nombre": user.nombre,
            "apellido": user.apellido,
            "email": user.email,
            "rol": user.rol.nombre if user.rol else None,
            "sector": user.sector.nombre if user.sector else None,
            "sector_id": user.sector_id
        }
    }), 200


def _vencimiento_comedor(emitido: datetime) -> datetime | None:
    """Fin de la primera comida que termina después de emitido el token, más un margen."""
    candidatos = []
    for horario in AjusteService.horarios_comida().values():
        h, m = map(int, horario["fin"].split(":"))
        fin = emitido.replace(hour=h, minute=m, second=0, microsecond=0)
        if fin > emitido:
            candidatos.append(fin)
    return min(candidatos) + MARGEN_COMEDOR if candidatos else None
