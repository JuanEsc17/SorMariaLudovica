"""Controlador de la aplicación privada: módulo de personal."""
from flask import Blueprint, render_template
#Todo el CRUD de personal(personal/residente), listado, creación, edición, eliminación
#ademas de importacion de CSV masiva
bp = Blueprint("personal", __name__, url_prefix="/admin/personal")


@bp.get("/")
def index():
    """Muestra el listado de personal."""
    return render_template("personal/index.html")