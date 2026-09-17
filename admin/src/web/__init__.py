from flask import Flask
from src.web.handlers import error 

def create_app():
    app = Flask(__name__)

    @app.route('/')
    def home():
        return 'Hola Mundo'

    app.register_error_handler(404, error.not_found)

    return app