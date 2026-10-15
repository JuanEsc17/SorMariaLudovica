# src/core/services/auth_service.py
from typing import Optional, Tuple
from flask import current_app
from werkzeug.security import check_password_hash
from src.core.database import db
from src.core.models.Usuario import Usuario 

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
