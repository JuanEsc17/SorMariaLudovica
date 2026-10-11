"""Decoradores de autenticación y autorización para los endpoints de la API."""
from functools import wraps

from flask import current_app, g, request

from src.web.api.auth import obtener_usuario_desde_peticion
from src.web.handlers import errors

ADMINISTRADOR = "Administrador"
SERVICIO_ALIMENTACION = "Servicio de Alimentacion"
SECTOR_COMEDOR = "Sector Comedor"
JEFE_SERVICIO = "Jefe de Servicio"

def api_permiso_requerido(nombre_permiso: str):
    """
    Verifica que la petición esté autenticada (401) y que el usuario
    posea el permiso especificado a través de su rol (403).
    """
    def decorador(funcion):
        @wraps(funcion)
        def envoltorio(*args, **kwargs):
            usuario = obtener_usuario_desde_peticion()
            if not usuario or not usuario.activo:
                return errors.unauthorized()

            if not usuario.tiene_permiso(nombre_permiso):
                return errors.forbidden()

            g.usuario = usuario
            return funcion(*args, **kwargs)
        return envoltorio
    return decorador


def api_roles_requeridos(*roles):
    """
    Protege un endpoint de la API exigiendo autenticación y uno de los roles indicados.

    Primero verifica la autenticación (401) y recién después el rol (403),
    antes de evaluar cualquier regla de negocio del endpoint.
    El usuario autenticado queda disponible en `g.usuario`.

    Args:
        *roles: nombres de los roles habilitados para acceder al endpoint.
    """
    def decorador(funcion):
        @wraps(funcion)
        def envoltorio(*args, **kwargs):
            usuario = obtener_usuario_desde_peticion()
            if not usuario or not usuario.activo:
                current_app.logger.warning("Acceso no autenticado a %s", request.path)
                return errors.unauthorized()

            if not usuario.rol or usuario.rol.nombre not in roles:
                current_app.logger.warning(
                    "Usuario %s sin permiso para %s", usuario.id, request.path
                )
                return errors.forbidden()

            g.usuario = usuario
            return funcion(*args, **kwargs)
        return envoltorio
    return decorador
