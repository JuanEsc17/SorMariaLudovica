from flask import Flask
from flask import render_template, jsonify, request
from src.web.handlers import errors
from .config import config
from src.web.controllers import sectors, menu, personnel
from src.core.database import db, create_tables

def create_app(env="development"):
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="../../static"
    )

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

    app.register_error_handler(404, errors.not_found)
    app.register_error_handler(401, errors.unauthorized)
    app.register_error_handler(500, errors.internal_server_error)
    app.register_error_handler(403, errors.forbidden)

    return app