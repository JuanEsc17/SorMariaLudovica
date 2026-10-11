"""Autenticación y autorización basada en permisos (modulo_accion)."""
from functools import wraps

from flask import abort, flash, g, redirect, session, url_for

from src.core.database import db
from src.core.models.Usuario import Usuario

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


def get_current_user() -> Usuario | None:
    #Devuelve el usuario de la sesión, recargado desde la base (cacheado por request)
    if not hasattr(g, "current_user"):
        user_id = session.get("user_id")
        g.current_user = db.session.get(Usuario, user_id) if user_id else None
    return g.current_user


def _sesion_invalida():
    #Limpia la sesión y redirige al login
    session.clear()
    flash("Debe iniciar sesión para acceder al panel de administración.", "warning")
    return redirect(url_for("admin_auth.login"))


def login_required(f):
    #Exige sesión válida y usuario activo (sin permiso específico)
    @wraps(f)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if user is None or not user.activo:
            return _sesion_invalida()
        return f(*args, **kwargs)
    return wrapper


def permission_required(permiso: str):
    #Exige sesión válida, usuario activo y que su rol tenga el permiso indicado
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if user is None or not user.activo:
                return _sesion_invalida()
            if not user.tiene_permiso(permiso):
                abort(403)
            return f(*args, **kwargs)
        return wrapper
    return decorator