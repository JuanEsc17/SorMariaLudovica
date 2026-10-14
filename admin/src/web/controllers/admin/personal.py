"""Controlador de la aplicación privada: módulo de personal."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from ....core.services import personnel_services
from ....core.models.Sector import Sector
from ....core.models.TipoPersonal import TipoPersonal
from ....core.models.TipoMenu import TipoMenu
from sqlalchemy import select
from ....core.database import db
from ....web.api.auth import obtener_usuario_desde_peticion
import io
import csv

bp = Blueprint("personal", __name__, url_prefix="/admin/personal")


@bp.get("/")
def index():
    """Muestra el listado de personal con filtros y paginación."""

    # Obtengo el usuario autenticado actual mediante función del sistema.
    current_user = obtener_usuario_desde_peticion()

    # Obtengo parámetros de la query string (filtros y ordenamiento)
    q = request.args.get("q", "").strip() # Lo que el usuario escribe en la barra de busqueda.
    sector_id = request.args.get("sector_id", type=int)
    tipo_personal_id = request.args.get("tipo_personal_id", type=int)
    estado_str = request.args.get("estado", "activo")

    page = request.args.get("page", 1, type=int)
    per_page = 25  # Máximo de registros por página.

    order_by = request.args.get("order_by", "apellido")
    order_dir = request.args.get("order_dir", "asc")

    # Empaqueto los filtros para personnel_services.list_all_personnel
    filters = {
        "page": page,
        "per_page": per_page,
    }

    if q:
        filters["q"] = q

    if sector_id:
        filters["sector_id"] = sector_id
    
    if tipo_personal_id:
        filters["tipo_personal_id"] = tipo_personal_id

    # Manejo del estado del personal.
    if estado_str == "activo":
        filters["activo"] = "true"
    elif estado_str == "inactivo":
        filters["activo"] = "false"

    # Llamar al servicio pasando los filtros y el usuario autenticado real
    results, total = personnel_services.list_all_personnel(filters, current_user=current_user)

    # Calcular total de páginas para la paginación de la plantilla
    total_paginas = (total + per_page - 1) // per_page if total > 0 else 1

    paginacion = {
        "pagina": page,
        "total_items": total,
        "total_paginas": total_paginas,
        "tiene_ant": page > 1,
        "tiene_sig": page < total_paginas
    }

    filtros_actuales = {
        "q": q,
        "sector_id": sector_id or "",
        "tipo_personal_id": tipo_personal_id or "",
        "estado": estado_str,
        "order_by": order_by,
        "order_dir": order_dir
    }

    # Obtengo las listas para los desplegables de la interfaz
    sectores = db.session.scalars(select(Sector).filter_by(activo=True)).all()
    tipos_personal = db.session.scalars(select(TipoPersonal)).all()

    return render_template(
        "personal/index.html",
        personal=results,
        paginacion=paginacion,
        filtros=filtros_actuales,
        sectores=sectores,
        tipos_personal=tipos_personal
    )


@bp.route("/nuevo", methods=["GET", "POST"])
def nuevo():
    """Registra un nuevo integrante del personal de forma manual."""
    sectores = db.session.scalars(select(Sector).filter_by(activo=True)).all()
    tipos_personal = db.session.scalars(select(TipoPersonal)).all()
    tipos_menu = db.session.scalars(select(TipoMenu)).all()

    if request.method == "POST":
        data = {
            "dni": request.form.get("dni"),
            "nombre": request.form.get("nombre"),
            "apellido": request.form.get("apellido"),
            "tipo_personal_id": request.form.get("tipo_personal_id", type=int),
            "tipo_menu_id": request.form.get("tipo_menu_id", type=int),
            "sector_id": request.form.get("sector_id", type=int) if request.form.get("sector_id") else None
        }

        new_person, errors = personnel_services.create_personnel(data)

        if errors:
            return render_template(
                "personal/nuevo.html",
                sectores=sectores,
                tipos_personal=tipos_personal,
                tipos_menu=tipos_menu,
                errors=errors,
                form_data=data
            )

        return redirect(url_for("personal.index"))

    return render_template(
        "personal/nuevo.html",
        sectores=sectores,
        tipos_personal=tipos_personal,
        tipos_menu=tipos_menu,
        errors=[],
        form_data={}
    )


@bp.route("/<int:id>/editar", methods=["GET", "POST"])
def editar(id):
    """Muestra el formulario de edición y procesa la modificación de un integrante del personal."""
    current_user = obtener_usuario_desde_peticion()

    persona, error = personnel_services.get_personnel_by_id(id, current_user=current_user)

    if error == "FORBIDDEN":
        flash("No tiene permisos para modificar este integrante del personal.", "error")
        return redirect(url_for("personal.index"))
    if not persona:
        flash("Integrante del personal no encontrado.", "error")
        return redirect(url_for("personal.index"))

    if request.method == "POST":
        data = {
            "dni": request.form.get("dni"),
            "nombre": request.form.get("nombre"),
            "apellido": request.form.get("apellido"),
            "tipo_personal_id": request.form.get("tipo_personal_id"),
            "sector_id": request.form.get("sector_id") or None,
            "tipo_menu_id": request.form.get("tipo_menu_id")
        }

        updated_persona, errors, status_code = personnel_services.update_personnel(id, data, current_user=current_user)

        if errors:
            sectores = personnel_services.list_all_sectors() if hasattr(personnel_services, 'list_all_sectors') else []
            tipos_personal = personnel_services.list_personnel_types()
            tipos_menu = personnel_services.list_menu_types() if hasattr(personnel_services, 'list_menu_types') else []
            return render_template(
                "personal/editar.html",
                persona=persona,
                sectores=sectores,
                tipos_personal=tipos_personal,
                tipos_menu=tipos_menu,
                errors=errors,
                form_data=data
            )

        flash("¡Personal actualizado exitosamente!", "success")
        return redirect(url_for("personal.index"))

    sectores = db.session.scalars(select(Sector).filter_by(activo=True)).all()
    tipos_personal = db.session.scalars(select(TipoPersonal)).all()
    tipos_menu = db.session.scalars(select(TipoMenu)).all()
    
    return render_template(
        "personal/editar.html",
        persona=persona,
        sectores=sectores,
        tipos_personal=tipos_personal,
        tipos_menu=tipos_menu
    )


@bp.post("/<int:id>/eliminar")
def eliminar(id):
    """Procesa la eliminación o baja lógica de una persona."""
    current_user = obtener_usuario_desde_peticion()

    success, message, status_code = personnel_services.delete_personnel(id, current_user=current_user)

    if success:
        flash(message, "success")
    else:
        flash(message, "error")

    return redirect(url_for("personal.index"))


@bp.get("/<int:id>")
def detalle(id):
    """Muestra la vista de detalle de un integrante del personal."""
    current_user = obtener_usuario_desde_peticion()

    persona, error = personnel_services.get_personnel_by_id(id, current_user=current_user)

    if error == "FORBIDDEN":
        flash("No tiene permisos para ver este integrante del personal.", "error")
        return redirect(url_for("personal.index"))
    if not persona:
        flash("Integrante del personal no encontrado.", "error")
        return redirect(url_for("personal.index"))

    return render_template("personal/detalle.html", persona=persona)



@bp.route("/importar", methods=["GET", "POST"])
def importar_csv():
    """Muestra el formulario de importación masiva y procesa el archivo CSV."""
    current_user = obtener_usuario_desde_peticion()

    if request.method == "POST":
        if "file" not in request.files:
            flash("No se a seleccionado ningun archivo.", "error")
            return redirect(request.url)

        file = request.files["file"]

        if file.filename == "":
            flash("El archivo seleccionado nop tiene nombre.", "error")
            return redirect(request.url)

        if not file.filename.endswith(".csv"):
            flash("El archivo debe tener extensión .csv", "error")
            return redirect(request.url)

        try:
            # Leer el archivo decodificando a utf-8
            stream = io.TextIOWrapper(file.stream, encoding="utf-8")
            csv_reader = csv.DictReader(stream)
            
            # Llamamos al servicio encargado de procesar las filas del CSV
            exitosos, errores = personnel_services.import_personnel_from_csv(csv_reader, current_user=current_user)
            
            if exitosos > 0:
                flash(f"Se importaron {exitosos} registros correctamente.", "success")
            if errores:
                for err in errores:
                    flash(err, "error")
                    
        except Exception as e:
            flash(f"Ocurrió un error al procesar el archivo CSV: {str(e)}", "error")

        return redirect(url_for("personal.index"))

    return render_template("personal/importar.html")