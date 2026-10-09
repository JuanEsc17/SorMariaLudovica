"""Controlador de la aplicación privada: módulo de sectores."""
from flask import Blueprint, render_template, request
from src.core.services.sector_service import listar_sectores
from src.core import obtener_jefes_servicio

#todo el CRUD de sectores, listado, creación, edición, eliminación
bp = Blueprint("sectores", __name__, url_prefix="/admin/sectores")


@bp.get("/")
def index():
    """Muestra el listado de sectores."""
    #1. Leer parámetros de la URL
    page = request.args.get("page", 1, type=int)
    nombre = request.args.get("nombre", "").strip()
    estado = request.args.get("estado", "todos")
    jefe_id = request.args.get("jefe_id", type=int)
    order_by = request.args.get("order_by", "nombre")
    order_dir = request.args.get("order_dir", "asc")

    #2. Agrupar filtros para reenviarlos al template 
    filtros = {
        "page": page,
        "nombre": nombre,
        "estado": estado,
        "jefe_id": jefe_id,
        "order_by": order_by,
        "order_dir": order_dir
    }

    #3. Consultar los datos paginados y filtrados
    #paginacion nos devolvera los sectores, total de paginas, etc.
    resultado_paginado = listar_sectores(
        pagina=page,
        nombre=nombre,
        estado=estado,
        jefe_id=jefe_id,
        ordenar=order_by,
        direccion=order_dir
    )

    #4. Obtener listas para combos
    jefes = obtener_jefes_servicio()

    return render_template(
        "sectores/index.html",
        sectores=resultado_paginado["items"],
        paginacion=resultado_paginado,
        filtros=filtros,
        jefes=jefes,
    )

@bp.get("/<int:id>/editar")
def editar(id):
    """Muestra el formulario de edición de un sector."""
    return f"Editar sector {id}"  # Lo completamos en el paso siguiente


@bp.post("/<int:id>/eliminar")
def eliminar(id):
    """Elimina o desactiva un sector."""
    return f"Eliminar sector {id}"  # Lo completamos más adelante


@bp.get("/nuevo")
def nuevo():
    """Muestra el formulario de creación de un nuevo sector."""
    return render_template("sectores/nuevo.html")