"""Controlador de la aplicación privada: módulo de ajustes."""
from flask import Blueprint, render_template

bp = Blueprint("ajustes", __name__, url_prefix="/admin/ajustes")


@bp.get("/")
def index():
    """Muestra el listado de ajustes."""
    return render_template("ajustes/index.html")