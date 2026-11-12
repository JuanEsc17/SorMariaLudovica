# src/core/services/auth_service.py
import os
from typing import Optional, Tuple
from flask import current_app
from werkzeug.security import check_password_hash
from src.core.database import db
from src.core.models.Usuario import Usuario 
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

class AuthService:
    """Lógica de negocio para la autenticación de usuarios."""

    @staticmethod
    def authenticate_user(email: str, password: str) -> Tuple[Optional[Usuario], Optional[str]]:
        if not email or not password:
            current_app.logger.warning(
                "Intento de inicio de sesión fallido: faltan credenciales."
            )
            return None, "Debe ingresar email y contraseña."

        # Buscar usuario en la base de datos
        user = db.session.query(Usuario).filter(
            Usuario.email == email.strip().lower()
        ).first()

        if not user:
            current_app.logger.warning(
                "Intento de inicio de sesión fallido: usuario no encontrado."
            )
            return None, "Credenciales inválidas."

        if not user.activo:
            current_app.logger.warning(
                "Intento de inicio de sesión de usuario inactivo: ID %s.",
                user.id,
            )
            return None, "El usuario se encuentra inactivo o bloqueado."

        # Verificar contraseña hasheada
        if not check_password_hash(user.password, password.strip()):
            current_app.logger.warning(
                "Credenciales inválidas para el usuario ID %s.",
                user.id,
            )
            return None, "Credenciales inválidas."

        current_app.logger.info(
            "Autenticación exitosa para el usuario ID %s.",
            user.id,
        )

        return user, None

    @staticmethod
    def authenticate_google(token_google: str) -> Tuple[Optional[Usuario], Optional[str], int]:
        """
        Verifica un ID token de Google y autentica al usuario
        si existe, está activo y tiene un rol permitido.
        """

        if not token_google:
            return None, "Falta el ID token de Google.", 400

        client_id = current_app.config.get("GOOGLE_CLIENT_ID") or os.getenv("GOOGLE_CLIENT_ID")

        if not client_id:
            current_app.logger.error(
                "No está configurado GOOGLE_CLIENT_ID."
            )
            return None, "Error de configuración del servidor.", 500

        # Verificar firma, emisor, audiencia y vencimiento del token.
        try:
            datos_google = id_token.verify_oauth2_token(
                token_google,
                google_requests.Request(),
                audience=client_id
            )

        except ValueError:
            current_app.logger.warning(
                "Se recibió un ID token de Google inválido o vencido."
            )
            return None, "El token de Google es inválido o expiró.", 401

        # Obtener el email desde el token verificado.
        email = (datos_google.get("email") or "").strip().lower()

        # Comprobar que Google haya verificado el email.
        if not email or not datos_google.get("email_verified"):
            return None, "La cuenta de Google no tiene un email verificado.", 401

        # Buscar un usuario previamente registrado.
        user = db.session.query(Usuario).filter(
            Usuario.email == email
        ).first()

        if not user:
            return None, (
                "No existe una cuenta registrada con este email."
            ), 403

        # Comprobar que el usuario esté activo.
        if not user.activo:
            return None, (
                "El usuario se encuentra inactivo o bloqueado."
            ), 403

        # Solamente pueden ingresar estos roles.
        roles_permitidos = {
            "Jefe de Servicio",
            "Servicio de Alimentacion",
            "Sector Comedor"
        }

        nombre_rol = user.rol.nombre if user.rol else None

        if nombre_rol not in roles_permitidos:
            mensaje = (
                "Acceso denegado. Los usuarios con rol Administrador deben ingresar por el panel de administración."
                if nombre_rol == "Administrador"
                else "No tiene permisos para acceder a esta aplicación."
            )
            return None, mensaje, 403

        current_app.logger.info(
            "Autenticación con Google exitosa para el usuario ID %s.",
            user.id
        )

        return user, None, 200
