from flask import Flask
from flask import render_template, jsonify, request,session
from src.web.handlers import errors
from src.web.handlers.mantenimiento import register_maintenance
from .config import config
from src.web.api import sectors, menu, personnel, cupos, configuration, authorized_meals, deliveries, requests, authorizations, summaries, personnel_types, health, resident_lunches, authorization_dates
from src.web.controllers.admin import auth, usuarios, sectores, personal, tipos_menu, ajustes,perfil
from src.core.database import db, create_tables
from src.web.decorators.auth import get_current_user, login_required
from src.web.api.auth import bp as auth_bp
from flask_session import Session
from src.web.config_logs import configurar_logging

session_ext = Session()

def create_app(env="development", static_folder="../../static"):
    app = Flask(
        __name__, static_folder=static_folder)

    configurar_logging(app)

    app.json.sort_keys = False  # para que no ordene las llaves del json alfabeticamente y las deje en el orden que las ponemos

    app.config.from_object(config[env])
    if not app.config.get("GOOGLE_CLIENT_ID"):
        import os
        from pathlib import Path
        from dotenv import load_dotenv
        _admin_dir = Path(__file__).resolve().parents[2]
        load_dotenv(_admin_dir.parent / ".env")
        load_dotenv(_admin_dir / ".env")
        load_dotenv(_admin_dir / ".env.production")
        load_dotenv(Path.cwd() / ".env")
        load_dotenv(Path.cwd() / ".env.production")
        app.config["GOOGLE_CLIENT_ID"] = os.getenv("GOOGLE_CLIENT_ID") or os.getenv("VITE_GOOGLE_CLIENT_ID")
    db.init_app(app)
    with app.app_context():
        create_tables()
        from src.core.seeds.permissions import seed_permissions
        seed_permissions()

    session_ext.init_app(app)
    register_maintenance(app)

    @app.before_request
    def handle_cors_preflight():
        if request.method == "OPTIONS" and request.path.startswith("/api/"):
            return app.make_default_options_response()

    @app.after_request
    def add_cors_headers(response):
        if request.path.startswith("/api/"):
            response.headers["Access-Control-Allow-Origin"] = request.headers.get("Origin", "*")
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response.headers["Access-Control-Expose-Headers"] = "Content-Disposition"
        return response

    @app.route('/')
    @login_required
    def home():
        return render_template('home.html')

    @app.context_processor#los templates Jinja puedan preguntar por permisos
    def inyectar_permisos():
        user = get_current_user()
        return {"tiene_permiso": (lambda p: bool(user and user.tiene_permiso(p)))}
    
    for modulo in (auth, usuarios, sectores, personal, tipos_menu, ajustes,perfil):
        app.register_blueprint(modulo.bp)

    app.register_blueprint(requests.bp, url_prefix="/api/requests")
    app.register_blueprint(authorizations.bp, url_prefix="/api/authorizations") 
    app.register_blueprint(authorization_dates.bp, url_prefix="/api/authorization-dates")
    app.register_blueprint(sectors.bp, url_prefix="/api/sectors")
    app.register_blueprint(menu.bp, url_prefix="/api/menu-types")
    app.register_blueprint(personnel.bp, url_prefix="/api/personnel")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(cupos.bp, url_prefix="/api/quotas")
    app.register_blueprint(configuration.bp, url_prefix="/api/configuration")
    app.register_blueprint(authorized_meals.bp, url_prefix="/api/authorized-meals")
    app.register_blueprint(deliveries.bp, url_prefix="/api/deliveries")
    app.register_blueprint(summaries.bp, url_prefix="/api/summaries")
    app.register_blueprint(personnel_types.bp, url_prefix="/api/personnel-types") 
    app.register_blueprint(resident_lunches.bp, url_prefix="/api/resident-lunches")
    app.register_blueprint(health.bp, url_prefix="/api/health")

    app.register_error_handler(404, errors.not_found)
    app.register_error_handler(401, errors.unauthorized)
    app.register_error_handler(500, errors.internal_server_error)
    app.register_error_handler(403, errors.forbidden)
    app.register_error_handler(400, errors.bad_request)
    app.register_error_handler(405, errors.method_not_allowed)
    app.register_error_handler(409, errors.conflict)

    return app
