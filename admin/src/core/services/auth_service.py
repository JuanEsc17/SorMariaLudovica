# src/core/services/auth_service.py
from typing import Optional, Tuple
from werkzeug.security import check_password_hash
from src.core.database import db
from src.core.models.Usuario import Usuario  # Usando la clase con el nombre exacto de tu modelo

class AuthService:
    """Lógica de negocio para la autenticación de usuarios."""

    @staticmethod
    def authenticate_user(email: str, password: str) -> Tuple[Optional[Usuario], Optional[str]]:
        if not email or not password:
            return None, "Debe ingresar email y contraseña."

        # Buscar usuario en la base de datos
        user = db.session.query(Usuario).filter(Usuario.email == email.strip().lower()).first()

        if not user:
            return None, "Credenciales inválidas."

        if not user.activo:
            return None, "El usuario se encuentra inactivo o bloqueado."

        # Verificar contraseña hasheada
        if not check_password_hash(user.password, password.strip()):
            return None, "Credenciales inválidas."

        return user, None