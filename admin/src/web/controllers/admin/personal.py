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
import logging

bp = Blueprint("personal", __name__, url_prefix="/admin/personal")


@bp.get("/")
def index():
    """
    Muestra el listado de personal aplicando filtros, ordenamiento y paginación.

    Args:
        Ninguno (utiliza request.args para extraer los parámetros de consulta de la URL).

    Returns:
        Response: Renderiza la plantilla HTML 'personal/index.html' con la lista paginada de personal, 
                  los datos de paginación, filtros actuales y los catálogos de sectores y tipos.
    """
    current_user = obtener_usuario_desde_peticion()
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))

    # Obtengo parámetros de la query string (filtros y ordenamiento)
    q = request.args.get("q", "").strip()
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

    logging.info(f"El usuario {user_identifier} consultó el listado de personal (Total resultados: {total}).")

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
    """
    Muestra el formulario para registrar un nuevo integrante del personal y procesa su alta manual.

    Args:
        Ninguno (utiliza request.form para los datos enviados por método POST).

    Returns:
        Response: Redirecciona al listado de personal en caso de éxito, o renderiza nuevamente 
                  el formulario con los errores de validación y datos ingresados si falla.
    """
    current_user = obtener_usuario_desde_peticion()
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
            logging.warning(f"Fallo en la creación manual de personal por {user_identifier} (DNI: {data.get('dni')}): {errors}")
            return render_template(
                "personal/nuevo.html",
                sectores=sectores,
                tipos_personal=tipos_personal,
                tipos_menu=tipos_menu,
                errors=errors,
                form_data=data
            )

        logging.info(f"Personal creado manualmente con éxito por {user_identifier} (ID: {new_person.id}, DNI: {new_person.dni}).")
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
    """
    Muestra el formulario de edición y procesa la modificación de un integrante del personal existente.

    Args:
        id (int): ID único del registro de personal a editar.

    Returns:
        Response: Redirecciona al listado de personal en caso de éxito o error de permisos/inexistencia, 
                  o renderiza el formulario con errores si la validación falla.
    """
    current_user = obtener_usuario_desde_peticion()
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))

    persona, error = personnel_services.get_personnel_by_id(id, current_user=current_user)

    if error == "FORBIDDEN":
        logging.warning(f"Acceso denegado (FORBIDDEN): El usuario {user_identifier} intentó editar el registro de personal ID {id}.")
        flash("No tiene permisos para modificar este integrante del personal.", "error")
        return redirect(url_for("personal.index"))
    if not persona:
        logging.warning(f"Recurso no encontrado: El usuario {user_identifier} intentó editar un personal inexistente (ID {id}).")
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
            logging.warning(f"Error al intentar actualizar el personal ID {id} por {user_identifier}: {errors}")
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

        logging.info(f"Personal ID {id} actualizado exitosamente por {user_identifier}.")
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
    """
    Procesa la eliminación física o baja lógica de un integrante del personal.

    Args:
        id (int): ID único del registro de personal a eliminar o dar de baja.

    Returns:
        Response: Redirecciona al listado de personal con un mensaje flash indicando el resultado.
    """
    current_user = obtener_usuario_desde_peticion()
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))

    success, message, status_code = personnel_services.delete_personnel(id, current_user=current_user)

    if success:
        logging.info(f"Operación de baja/eliminación ejecutada con éxito para el personal ID {id} por {user_identifier}.")
        flash(message, "success")
    else:
        logging.warning(f"Falló la operación de baja/eliminación para el personal ID {id} por {user_identifier}: {message}")
        flash(message, "error")

    return redirect(url_for("personal.index"))


@bp.get("/<int:id>")
def detalle(id):
    """
    Muestra la vista de detalle de un integrante del personal validando permisos de acceso.

    Args:
        id (int): ID único del registro de personal a consultar.

    Returns:
        Response: Renderiza la plantilla de detalle con el objeto persona, o redirecciona al listado 
                  si no se encuentra o el usuario no tiene permisos (FORBIDDEN).
    """
    current_user = obtener_usuario_desde_peticion()
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))

    persona, error = personnel_services.get_personnel_by_id(id, current_user=current_user)

    if error == "FORBIDDEN":
        logging.warning(f"Acceso denegado (FORBIDDEN): El usuario {user_identifier} intentó ver el registro de personal ID {id}.")
        flash("No tiene permisos para ver este integrante del personal.", "error")
        return redirect(url_for("personal.index"))
    if not persona:
        logging.warning(f"Recurso no encontrado: El usuario {user_identifier} intentó consultar un personal inexistente (ID {id}).")
        flash("Integrante del personal no encontrado.", "error")
        return redirect(url_for("personal.index"))

    logging.info(f"El usuario {user_identifier} consultó el detalle del personal ID {id}.")
    return render_template("personal/detalle.html", persona=persona)


@bp.route("/importar", methods=["GET", "POST"])
def importar_csv():
    """
    Muestra el formulario de importación masiva y procesa el archivo CSV recibido.

    Args:
        Ninguno (utiliza request.files para capturar el archivo subido mediante POST).

    Returns:
        Response: Redirecciona al listado de personal tras procesar el archivo o muestra mensajes de error 
                  si el archivo no es válido.
    """
    current_user = obtener_usuario_desde_peticion()
    user_identifier = getattr(current_user, 'email', getattr(current_user, 'username', 'Desconocido'))

    if request.method == "POST":
        if "file" not in request.files:
            logging.warning(f"Intento de importación CSV fallido por {user_identifier}: No se seleccionó ningún archivo.")
            flash("No se ha seleccionado ningún archivo.", "error")
            return redirect(request.url)

        file = request.files["file"]

        if file.filename == "":
            logging.warning(f"Intento de importación CSV fallido por {user_identifier}: Archivo sin nombre.")
            flash("El archivo seleccionado no tiene nombre.", "error")
            return redirect(request.url)

        if not file.filename.endswith(".csv"):
            logging.warning(f"Intento de importación CSV fallido por {user_identifier}: Extensión de archivo inválida ({file.filename}).")
            flash("El archivo debe tener extensión .csv", "error")
            return redirect(request.url)

        try:
            # Leer el archivo decodificando a utf-8
            logging.info(f"El usuario {user_identifier} inició el procesamiento del archivo CSV: {file.filename}")
            stream = io.TextIOWrapper(file.stream, encoding="utf-8")
            csv_reader = csv.DictReader(stream)
            
            # Llamamos al servicio encargado de procesar las filas del CSV
            exitosos, errores = personnel_services.import_personnel_from_csv(csv_reader, current_user=current_user)
            
            # Registro de evento exitoso en el controlador
            logging.info(f"Importación CSV finalizada para {user_identifier}. Exitosos: {exitosos}, Errores: {len(errores)}")
            flash(f"Importación finalizada. Registros exitosos: {exitosos}, con errores en {len(errores)} filas.", "success" if not errores else "warning")
                    
        except Exception as e:
            logging.error(f"Error crítico procesando archivo CSV de personal por {user_identifier}: {str(e)}")
            flash(f"Ocurrió un error al procesar el archivo CSV: {str(e)}", "error")

        return redirect(url_for("personal.index"))

    return render_template("personal/importar.html")