from flask import Flask
from src.web.handlers import errors

def create_app():
    app = Flask(__name__)

    @app.route('/')
    def home():
        return 'Hola Mundo'

    app.register_error_handler(404, errors.not_found)
    app.register_error_handler(401, errors.unauthorized)
    app.register_error_handler(500, errors.internal_server_error)

    return app