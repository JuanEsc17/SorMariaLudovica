"""Controlador de la aplicación privada: módulo de usuarios."""
from flask import Blueprint, render_template
#Todas las operacion CRUD sobre usuarios
#Crear,consultar,modificar,eliminar,bloquear,desbloquear,asignar roles,asignar permisos,de usuarios
bp = Blueprint("usuarios", __name__, url_prefix="/admin/usuarios")


@bp.get("/")
def index():
    """Muestra el listado de usuarios."""
    return render_template("usuarios/index.html")