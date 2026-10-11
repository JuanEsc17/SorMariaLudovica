"""Modo mantenimiento: bloquea el sitio con un 503 cuando está activo."""
from flask import jsonify, render_template, request

from src.core.services.ajuste_service import AjusteService
from src.web.decorators.auth import get_current_user

##CONSULTAR si esta bien aca o donde ponerlo porq se ejecuta antes del request
def register_maintenance(app):
    """Registra el before_request de mantenimiento sobre la app."""

    @app.before_request
    def modo_mantenimiento():
        if request.endpoint in (None, "static"):
            return
        if request.path.startswith("/api/configuration"):
            return  # el frontend necesita leer el mensaje
        if not AjusteService.mantenimiento_activo():
            return
        if request.endpoint in ("admin_auth.login", "admin_auth.logout"):
            return
        user = get_current_user()
        if user and user.activo and user.tiene_permiso("setting_update"):
            return

        mensaje = AjusteService.mensaje_mantenimiento()
        if request.path.startswith("/api/"):
            return jsonify({"error": {"code": 503,
                                    "message": "Sitio en mantenimiento",
                                    "description": mensaje}}), 503
        return render_template("mantenimiento.html", mensaje=mensaje), 503