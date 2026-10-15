from flask import Blueprint, render_template, request, redirect, url_for, flash
from ....core.services import personnel_services
from ....core.models.Sector import Sector
from ....core.models.TipoPersonal import TipoPersonal
from ....core.models.TipoMenu import TipoMenu
from sqlalchemy import select
from ....core.database import db
from ...decorators.auth import login_required, permission_required, get_current_user
import io
import csv
import logging

bp = Blueprint("personal", __name__, url_prefix="/admin/personal")


@bp.get("/")
@login_required
@permission_required("personnel_index")
def index():
    """
    Muestra el listado de personal aplicando filtros, ordenamiento y paginación.

    Args:
        Ninguno (utiliza request.args para extraer los parámetros de consulta de la URL).

    Returns:
        Response: Renderiza la plantilla HTML 'personal/index.html' con la lista paginada de personal, 
                  los datos de paginación, filtros actuales y los catálogos de sectores y tipos.
    """
    current_user = get_current_user()
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))

    q = request.args.get("q", "").strip()
    sector_id = request.args.get("sector_id", type=int)
    tipo_personal_id = request.args.get("tipo_personal_id", type=int)
    estado_str = request.args.get("estado", "activo")

    page = request.args.get("page", 1, type=int)
    per_page = 25

    filters = {"page": page, "per_page": per_page}
    if q:
        filters["q"] = q
    if sector_id:
        filters["sector_id"] = sector_id
    if tipo_personal_id:
        filters["tipo_personal_id"] = tipo_personal_id

    if estado_str == "activo":
        filters["activo"] = "true"
    elif estado_str == "inactivo":
        filters["activo"] = "false"

    results, total = personnel_services.list_all_personnel(filters, current_user=current_user)
    logging.info(f"El usuario {user_identifier} consultó el listado de personal (Total resultados: {total}).")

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
        "estado": estado_str
    }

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
@login_required
@permission_required("personnel_new")
def nuevo():
    """
    Muestra el formulario para registrar un nuevo integrante del personal y procesa su alta manual.

    Args:
        Ninguno (utiliza request.form para los datos enviados por método POST).

    Returns:
        Response: Redirecciona al listado de personal en caso de éxito, o renderiza nuevamente 
                  el formulario con los errores de validación y datos ingresados si falla.
    """
    current_user = get_current_user()
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))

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
            logging.warning(f"Fallo en la creación manual de personal por {user_identifier}: {errors}")
            return render_template(
                "personal/nuevo.html",
                sectores=sectores,
                tipos_personal=tipos_personal,
                tipos_menu=tipos_menu,
                errors=errors,
                form_data=data
            )

        logging.info(f"Personal creado con éxito por {user_identifier} (ID: {new_person.id}).")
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
@login_required
@permission_required("personnel_update")
def editar(id):
    """
    Muestra el formulario de edición y procesa la modificación de un integrante del personal existente.

    Args:
        id (int): ID único del registro de personal a editar.

    Returns:
        Response: Redirecciona al listado de personal en caso de éxito o error, 
                  o renderiza el formulario con errores si la validación falla.
    """
    current_user = get_current_user()
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))

    persona, error = personnel_services.get_personnel_by_id(id, current_user=current_user)

    if error == "FORBIDDEN":
        logging.warning(f"Acceso denegado (FORBIDDEN): El usuario {user_identifier} intentó editar el personal ID {id}.")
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
            sectores = db.session.scalars(select(Sector).filter_by(activo=True)).all()
            tipos_personal = db.session.scalars(select(TipoPersonal)).all()
            tipos_menu = db.session.scalars(select(TipoMenu)).all()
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
@login_required
@permission_required("personnel_destroy")
def eliminar(id):
    """
    Procesa la eliminación física o baja lógica de un integrante del personal.

    Args:
        id (int): ID único del registro de personal a eliminar o dar de baja.

    Returns:
        Response: Redirecciona al listado de personal con un mensaje flash indicando el resultado.
    """
    current_user = get_current_user()
    success, message, status_code = personnel_services.delete_personnel(id, current_user=current_user)

    if success:
        flash(message, "success")
    else:
        flash(message, "error")

    return redirect(url_for("personal.index"))


@bp.get("/<int:id>")
@login_required
@permission_required("personnel_show")
def detalle(id):
    """
    Muestra la vista de detalle de un integrante del personal.

    Args:
        id (int): ID único del registro de personal a consultar.

    Returns:
        Response: Renderiza la plantilla de detalle o redirecciona si no se encuentra o hay error FORBIDDEN.
    """
    current_user = get_current_user()
    persona, error = personnel_services.get_personnel_by_id(id, current_user=current_user)

    if error == "FORBIDDEN":
        flash("No tiene permisos para ver este integrante del personal.", "error")
        return redirect(url_for("personal.index"))
    if not persona:
        flash("Integrante del personal no encontrado.", "error")
        return redirect(url_for("personal.index"))

    return render_template("personal/detalle.html", persona=persona)


@bp.route("/importar", methods=["GET", "POST"])
@login_required
@permission_required("personnel_import")
def importar_csv():
    """
    Muestra el formulario de importación masiva y procesa el archivo CSV recibido.

    Args:
        Ninguno (utiliza request.files para capturar el archivo subido).

    Returns:
        Response: Redirecciona al listado de personal tras procesar el archivo.
    """
    current_user = get_current_user()

    if request.method == "POST":
        if "file" not in request.files:
            flash("No se ha seleccionado ningún archivo.", "error")
            return redirect(request.url)

        file = request.files["file"]
        if file.filename == "":
            flash("El archivo seleccionado no tiene nombre.", "error")
            return redirect(request.url)

        if not file.filename.endswith(".csv"):
            flash("El archivo debe tener extensión .csv", "error")
            return redirect(request.url)

        try:
            stream = io.TextIOWrapper(file.stream, encoding="utf-8")
            csv_reader = csv.DictReader(stream)
            exitosos, errores = personnel_services.import_personnel_from_csv(csv_reader, current_user=current_user)
            logging.info(f"Importación CSV finalizada. Exitosos: {exitosos}, Errores: {len(errores)}")
        except Exception as e:
            logging.error(f"Error crítico procesando CSV: {str(e)}")
            flash(f"Ocurrió un error al procesar el archivo CSV: {str(e)}", "error")

        return redirect(url_for("personal.index"))

    return render_template("personal/importar.html")