from flask import Flask
from flask import render_template


def create_app(env="development"):
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="../../static"
    )

    @app.route('/')
    def home():
        return render_template('home.html')

    return app