"""Controlador de la aplicación privada: módulo de sectores."""
from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app
from src.core.services.sector_service import listar_sectores
from src.core import obtener_jefes_servicio
from src.core.services.sector_service import eliminar_o_desactivar_sector
from src.core.database import db
from src.core.models.Sector import Sector
from src.core.models.Usuario import Usuario
from src.core.models.Rol import Rol
from src.web.decorators.auth import permission_required, get_current_user
from src.core.services.sector_service import actualizar_sector, crear_sector

#todo el CRUD de sectores, listado, creación, edición, eliminación
bp = Blueprint("sectores", __name__, url_prefix="/admin/sectores")


@bp.get("/")
@permission_required("sector_index")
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

    user = get_current_user()
    current_app.logger.info("Usuario %s consultó los sectores", user.id)

    return render_template(
        "sectores/index.html",
        sectores=resultado_paginado["items"],
        paginacion=resultado_paginado,
        filtros=filtros,
        jefes=jefes,
    )

@bp.get("/<int:id>/editar")
@permission_required("sector_update")
def editar(id):
    """Muestra el formulario de edición de un sector."""
    sector = db.session.get(Sector, id)
    if not sector:
        flash("Sector no encontrado.", "error")
        return redirect(url_for("sectores.index"))

    jefes = obtener_jefes_servicio()
    # IDs de los jefes actualmente asignados a este sector
    jefes_asignados_ids = [u.id for u in sector.usuarios]

    return render_template(
        "sectores/editar.html",
        sector=sector,
        jefes=jefes,
        jefes_asignados_ids=jefes_asignados_ids
    )


@bp.post("/<int:id>/editar")
@permission_required("sector_update")
def actualizar(id):
    """Procesa la actualización de un sector."""
    sector = db.session.get(Sector, id)
    if not sector:
        flash("Sector no encontrado.", "error")
        return redirect(url_for("sectores.index"))

    nombre = request.form.get("nombre", "").strip()
    descripcion = request.form.get("descripcion", "").strip()
    activo = "activo" in request.form
    jefes_ids = [int(x) for x in request.form.getlist("jefes_ids")]

    # --- Validaciones mínimas ---
    if not nombre:
        flash("El nombre es obligatorio.", "error")
        return redirect(url_for("sectores.editar", id=id))

    # Unicidad de nombre (excluyendo el sector actual)
    existente = db.session.query(Sector).filter(Sector.nombre.ilike(nombre), Sector.id != id).first()
    if existente:
        flash("Ya existe otro sector con ese nombre.", "error")
        return redirect(url_for("sectores.editar", id=id))

    # Regla: No desactivar si tiene usuarios activos asignados
    if not activo and any(u.activo for u in sector.usuarios):
        current_app.logger.warning("Intento fallido de desactivar sector %s con usuarios activos", id)
        flash("No se puede desactivar el sector porque tiene usuarios activos asignados.", "error")
        return redirect(url_for("sectores.editar", id=id))

    actualizar_sector(sector, nombre, descripcion, activo, jefes_ids)
    current_app.logger.info("Sector %s actualizado por el usuario %s", sector.id, get_current_user().id)
    flash(f"Sector '{sector.nombre}' actualizado con éxito.", "exito")
    return redirect(url_for("sectores.index"))


@bp.post("/<int:id>/eliminar")
@permission_required("sector_destroy")
def eliminar(id):
    """Elimina o desactiva un sector si tiene dependencias."""
    user = get_current_user()
    exito, mensaje = eliminar_o_desactivar_sector(id)
    if exito:
        current_app.logger.info("Usuario %s eliminó/desactivó sector %s: %s", user.id, id, mensaje)
        flash(mensaje, "success")
    else:
        current_app.logger.warning("Fallo al eliminar/desactivar sector %s: %s", id, mensaje)
        flash(mensaje, "error")
    return redirect(url_for("sectores.index")) 


@bp.get("/nuevo")
@permission_required("sector_new")
def nuevo():
    """Muestra el formulario de creación de un nuevo sector."""
    jefes = obtener_jefes_servicio()
    return render_template("sectores/nuevo.html", jefes=jefes)

@bp.post("/nuevo")
@permission_required("sector_new")
def crear():
    """Procesa la creacion de un nuevo sector"""
    nombre = request.form.get("nombre", "").strip() 
    descripcion = request.form.get("descripcion", "").strip()
    activo = "activo" in request.form
    jefes_ids = [int(x) for x in request.form.getlist("jefes_ids")]

    #--- Validaciones ---
    if not nombre:
        flash("El nombre es obligatorio", "error")
        return redirect(url_for("sectores.nuevo"))
    
    existente = db.session.query(Sector).filter(Sector.nombre.ilike(nombre)).first()

    if existente:
        current_app.logger.warning("Intento de crear sector duplicado: %s", nombre)
        flash("Ya existe otro sector con ese nombre", "error")
        return redirect(url_for("sectores.nuevo"))
    
    #crwacion
    sector = crear_sector(
        nombre=nombre,
        descripcion=descripcion,
        activo=activo,
        jefes_ids=jefes_ids,
    )

    user = get_current_user()
    current_app.logger.info("Usuario %s creó el sector: %s", user.id, sector.id)

    flash(f'Sector {sector.nombre} creado exitosamente', "exito")
    return redirect(url_for("sectores.index"))