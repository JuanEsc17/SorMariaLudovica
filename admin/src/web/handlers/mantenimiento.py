"""Modo mantenimiento: bloquea el portal operativo con 503 pero no afecta al Administrador."""
from flask import jsonify, render_template, request

from src.core.services.ajuste_service import AjusteService
from src.web.decorators.auth import ADMINISTRADOR, get_current_user


def register_maintenance(app):
    """Registra el before_request de mantenimiento sobre la app."""

    @app.before_request
    def modo_mantenimiento():
        # 1. Peticiones CORS preflight (OPTIONS) y archivos estáticos (CSS, JS, imágenes)
        if request.method == "OPTIONS" or request.endpoint in (None, "static"):
            return

        # 2. Endpoints que deben responder siempre (lectura de estado y health check)
        if request.path.startswith(("/api/configuration", "/api/health")):
            return

        # 3. Si el mantenimiento está apagado, flujo 100% normal
        if not AjusteService.mantenimiento_activo():
            return

        # 4. EL ADMINISTRADOR Y LA APP PRIVADA NUNCA SE BLOQUEAN:
        # Permite libre acceso a todas las rutas de la app privada (/admin/* y /perfil)
        if request.path.startswith(("/admin", "/perfil")):
            return

        # Si el usuario ya está autenticado con rol Administrador, puede navegar libremente
        user = get_current_user()
        if user and user.activo and (
            (user.rol and user.rol.nombre == ADMINISTRADOR)
            or user.tiene_permiso("setting_update")
        ):
            return

        mensaje = (
            AjusteService.mensaje_mantenimiento()
            or "El sitio se encuentra en mantenimiento. Por favor intente más tarde."
        )

        # 5. Para todas las rutas operativas de la API REST (/api/*): 503 JSON unificado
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

        # 6. Para accesos anónimos a la raíz web (/): pantalla informativa HTML
        return render_template("mantenimiento.html", mensaje=mensaje), 503