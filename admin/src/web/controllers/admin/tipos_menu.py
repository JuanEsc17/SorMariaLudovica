"""Controlador de la aplicación privada: módulo de tipos de menú."""
from flask import Blueprint, render_template

bp = Blueprint("tipos_menu", __name__, url_prefix="/admin/tipos_menu")


@bp.get("/")
def index():
    """Muestra el listado de tipos de menú."""
    return render_template("tipos_menu/index.html")