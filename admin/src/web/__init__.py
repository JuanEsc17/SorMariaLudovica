from flask import Flask
from flask import render_template
from src.web.handlers import errors

from .config import config


def create_app(env="development", static_folder="../../static"):
    app = Flask(
        __name__, static_folder=static_folder)

    app.config.from_object(config[env])

    @app.route('/')
    def home():
        return render_template('home.html')

    app.register_error_handler(404, errors.not_found)
    app.register_error_handler(401, errors.unauthorized)
    app.register_error_handler(500, errors.internal_server_error)

    return app