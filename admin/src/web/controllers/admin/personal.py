"""Controlador de la aplicación privada: módulo de personal."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from ....core.services import personnel_services
from ....core.models.Sector import Sector
from ....core.models.TipoPersonal import TipoPersonal
from ....core.models.TipoMenu import TipoMenu
from sqlalchemy import select
from ....core.database import db
from ....web.api.auth import obtener_usuario_desde_peticion

bp = Blueprint("personal", __name__, url_prefix="/admin/personal")


@bp.get("/")
def index():
    """Muestra el listado de personal con filtros y paginación."""

    # Obtengo el usuario autenticado actual mediante funcion del sistema.
    current_user = obtener_usuario_desde_peticion()

    # Obtengo parametros de la query string (filtros y ordenamiento)
    q = request.args.get("q", "").strip()
    sector_id = request.args.get("sector_id", type=int)
    tipo_personal_id = request.args.get("tipo_personal_id", type=int)
    estado_str = request.args.get("estado", "activo")

    page = request.args.get("page", 1, type=int)
    per_page = 25 # Maximo de registros por pagina.

    order_by = request.args.get("order_by", "apellido")
    order_dir = request.args.get("order_dir", "asc")

    # Empaqueto los filtros para personnel_services.list_all_personnel
    filters = {
        "page": page,
        "per_page": per_page,
    }

    if q:
        filters["dni"] = q
        filters["nombre"] = q

    if sector_id:
        filters["sector_id"] = sector_id
    
    if tipo_personal_id:
        filters["tipo_personal_id"] = tipo_personal_id

    # Manejo del estado del personal.
    if estado_str == "activo":
        filters["activo"] = "true"
    elif estado_str == "inactivo":
        filters["activo"] = "false"
    # Si es "todos", no agregamos la clave "activo" para que el servicio devuelva todo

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
    # Obtengo los catalogos necesarios para los desplegables del formulario.
    sectores = db.session.scalars(select(Sector).filter_by(activo=True)).all()
    tipos_personal = db.session.scalars(select(TipoPersonal)).all()
    tipos_menu = db.session.scalars(select(TipoMenu)).all()

    if request.method == "POST":
        # Recolecto datos del formulario
        data = {
            "dni": request.form.get("dni"),
            "nombre": request.form.get("nombre"),
            "apellido": request.form.get("apellido"),
            "tipo_personal_id": request.form.get("tipo_personal_id", type=int),
            "tipo_menu_id": request.form.get("tipo_menu_id", type=int),
            "sector_id": request.form.get("sector_id", type=int) if request.form.get("sector_id") else None
        }

        # Llamar al servicio que valida y crea a la persona.
        new_person, errors = personnel_services.create_personnel(data)

        if errors:
            # Si hay errores, volvemos a mostrar el formulario con los datos ingresados y los mensajes de error
            return render_template(
                "personal/nuevo.html",
                sectores=sectores,
                tipos_personal=tipos_personal,
                tipos_menu=tipos_menu,
                errors=errors,
                form_data=data
            )

        # Si se creo con exito, redirigimos al listado principal.
        return redirect(url_for("personal.index"))

    return render_template(
        "personal/index.html" if False else "personal/nuevo.html", # renderiza la vista nuevo.html
        sectores=sectores,
        tipos_personal=tipos_personal,
        tipos_menu=tipos_menu,
        errors=[],
        form_data={}
    )


@bp.get("/<int:id>/editar")
def editar(id):
    """Vista temporal para editar personal."""
    return f"Formulario de edición para el registro con ID: {id}"


@bp.post("/<int:id>/eliminar")
def eliminar(id):
    """Procesa la eliminación o baja lógica de una persona."""

    current_user = obtener_usuario_desde_peticion()

    # Llamo al servicoi de eliminacion que ya maneja si es baja logica o física
    success, message, status_code = personnel_services.delete_personnel(id, current_user=current_user)

    # Dependiendo del resultado, damos al usuario feedback de la operación.
    if success:
        flash(message, "success")
    else:
        flash(message, "error")

    return redirect(url_for("personal.index"))


@bp.get("/<int:id>")
def detalle(id):
    """Vista temporal para ver el detalle de una persona."""
    return f"Vista de detalle para el registro con ID: {id}"