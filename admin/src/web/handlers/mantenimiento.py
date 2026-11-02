"""Modo mantenimiento: bloquea el sitio con un 503 cuando está activo."""
from flask import jsonify, render_template, request

from src.core.services.ajuste_service import AjusteService
from src.web.decorators.auth import get_current_user


def register_maintenance(app):
    """Registra el before_request de mantenimiento sobre la app."""

    @app.before_request
    def modo_mantenimiento():
        # Permitir peticiones OPTIONS (CORS preflight) y recursos estáticos
        if request.method == "OPTIONS" or request.endpoint in (None, "static"):
            return

        # El frontend necesita leer /api/configuration (mensaje) y el kiosco monitorear /api/health
        if request.path.startswith(("/api/configuration", "/api/health")):
            return

        # El frontend necesita leer /api/configuration siempre para saber el estado y el mensaje
        if request.path.startswith("/api/configuration"):
            return

        # Si el mantenimiento no está activo, flujo normal
        if not AjusteService.mantenimiento_activo():
            return

        # Permitir login y logout de la app privada del Administrador
        if request.endpoint in ("admin_auth.login", "admin_auth.logout"):
            return

        # Administrador con permiso setting_update en la app privada Jinja para poder desactivarlo
        user = get_current_user()
        if user and user.activo and user.tiene_permiso("setting_update"):
            return

        mensaje = (
            AjusteService.mensaje_mantenimiento()
            or "El sitio se encuentra en mantenimiento. Por favor intente más tarde."
        )

        # Respuesta JSON para todos los endpoints de la API REST (/api/*)
        if request.path.startswith("/api/"):
            return (
                jsonify(
                    {
                        "error": {
                            "code": 503,
                            "message": "Sitio en mantenimiento",
                            "description": mensaje,
                        }
                    }
                ),
                503,
            )

        # Respuesta HTML para la app privada Jinja
        return render_template("mantenimiento.html", mensaje=mensaje), 503
