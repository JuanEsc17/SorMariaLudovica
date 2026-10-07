from flask import Flask
from flask import render_template, jsonify, request
from src.web.handlers import errors
from .config import config
from src.web.api import sectors, menu, personnel
from src.core.database import db, create_tables
from src.web.api.auth import bp as auth_bp

def create_app(env="development", static_folder="../../static"):
    app = Flask(
        __name__, static_folder=static_folder)

    app.json.sort_keys = False  # para que no ordene las llaves del json alfabeticamente y las deje en el orden que las ponemos

    app.config.from_object(config[env])
    db.init_app(app)
    with app.app_context():
        create_tables()

    @app.route('/')
    def home():
        return render_template('home.html')

    app.register_blueprint(sectors.bp, url_prefix="/api/sectors")
    app.register_blueprint(menu.bp, url_prefix="/api/menu-types")
    app.register_blueprint(personnel.bp, url_prefix="/api/personnel-types")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")

    app.register_error_handler(404, errors.not_found)
    app.register_error_handler(401, errors.unauthorized)
    app.register_error_handler(500, errors.internal_server_error)
    app.register_error_handler(403, errors.forbidden)

    return app