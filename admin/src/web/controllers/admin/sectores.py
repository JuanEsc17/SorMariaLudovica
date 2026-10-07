"""Controlador de la aplicación privada: módulo de sectores."""
from flask import Blueprint, render_template
#todo el CRUD de sectores, listado, creación, edición, eliminación
bp = Blueprint("sectores", __name__, url_prefix="/admin/sectores")


@bp.get("/")
def index():
    """Muestra el listado de sectores."""
    return render_template("sectores/index.html")