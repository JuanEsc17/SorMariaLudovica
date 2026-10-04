from typing import Optional, Tuple
from werkzeug.security import check_password_hash
from src.core.database import db
from src.core.models.User import User


class AuthService:
    """Servicio encargado de la lógica de autenticación y verificación de credenciales."""

    @staticmethod
    def authenticate_user(email: str, password: str) -> Tuple[Optional[User], Optional[str]]:
        """
        Valida las credenciales de un usuario.
        Retorna (usuario, None) si es válido, o (None, mensaje_error) si falla.
        """
        if not email or not password:
            return None, "Debe ingresar el correo electrónico y la contraseña."

        # 1. Buscar usuario por email en la BD
        user = db.session.query(User).filter(User.email == email.strip().lower()).first()

        if not user:
            return None, "Credenciales inválidas."

        # 2. Verificar que la cuenta esté activa (campo 'activo' de la captura)
        if not user.activo:
            return None, "El usuario se encuentra bloqueado o inactivo."

        # 3. Validar la contraseña (campo 'password' de la captura)
        if not check_password_hash(user.password, password):
            return None, "Credenciales inválidas."

        return user, None