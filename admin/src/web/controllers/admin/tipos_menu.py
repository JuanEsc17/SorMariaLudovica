"""Controlador de la aplicación privada: módulo de tipos de menú."""
from flask import Blueprint, render_template, request, flash, redirect, url_for,current_app

from src.core.services.menu_type_service import (
    listar_tipos_menu,
    obtener_tipo_menu_por_id,
    crear_tipo_menu,
    actualizar_tipo_menu,
    eliminar_tipo_menu,
    validar_nombre,
)
from src.web.decorators.auth import permission_required

bp = Blueprint("tipos_menu", __name__, url_prefix="/admin/tipos-menu")


@bp.get("/")
@permission_required("menu_type_index")
def index():
    """Muestra el listado de tipos de menú."""
    page = request.args.get("page", 1, type=int)
    nombre = request.args.get("nombre", "").strip()
    order_by = request.args.get("order_by", "nombre")
    order_dir = request.args.get("order_dir", "asc")

    filtros = {
        "page": page,
        "nombre": nombre,
        "order_by": order_by,
        "order_dir": order_dir,
    }

    resultado = listar_tipos_menu(
        pagina=page, nombre=nombre, ordenar=order_by, direccion=order_dir
    )

    return render_template(
        "tipos_menu/index.html",
        tipos=resultado["items"],
        paginacion=resultado,
        filtros=filtros,
    )


@bp.get("/nuevo")
@permission_required("menu_type_new")
def nuevo():
    """Muestra el formulario de creación."""
    return render_template("tipos_menu/nuevo.html", tipo=None, nombre="")


@bp.post("/nuevo")
@permission_required("menu_type_new")
def crear():
    """Procesa la creación de un tipo de menú."""
    nombre = request.form.get("nombre", "").strip()

    error = validar_nombre(nombre)
    if error:
        current_app.logger.warning(
            "Intento de creación de tipo de menú inválido. Error: %s", error
        )
        flash(error, "error")
        return render_template("tipos_menu/nuevo.html", tipo=None, nombre=nombre)

    tipo = crear_tipo_menu(nombre)
    flash(f"Tipo de menú '{tipo.nombre}' creado exitosamente.", "exito")
    return redirect(url_for("tipos_menu.index"))


@bp.get("/<int:id>/editar")
@permission_required("menu_type_update")
def editar(id):
    """Muestra el formulario de edición."""
    tipo = obtener_tipo_menu_por_id(id)
    if not tipo:
        current_app.logger.warning(
            "Intento de edición de tipo de menú inexistente. ID: %s", id
        )
        flash("Tipo de menú no encontrado.", "error")
        return redirect(url_for("tipos_menu.index"))
    return render_template("tipos_menu/editar.html", tipo=tipo, nombre=tipo.nombre)


@bp.post("/<int:id>/editar")
@permission_required("menu_type_update")
def actualizar(id):
    """Procesa la actualización de un tipo de menú."""
    tipo = obtener_tipo_menu_por_id(id)
    if not tipo:
        current_app.logger.warning(
            "Intento de actualización de tipo de menú inexistente. ID: %s", id
        )
        flash("Tipo de menú no encontrado.", "error")
        return redirect(url_for("tipos_menu.index"))

    nombre = request.form.get("nombre", "").strip()

    error = validar_nombre(nombre, excluir_id=id)
    if error:
        current_app.logger.warning(
            "Error de validación al actualizar tipo de menú ID %s: %s", id, error
        )
        flash(error, "error")
        return render_template("tipos_menu/editar.html", tipo=tipo, nombre=nombre)

    actualizar_tipo_menu(tipo, nombre)
    current_app.logger.info(
        "Tipo de menú actualizado. ID: %s, Nuevo nombre: %s", tipo.id, tipo.nombre
    )
    flash(f"Tipo de menú '{tipo.nombre}' actualizado con éxito.", "exito")
    return redirect(url_for("tipos_menu.index"))


@bp.post("/<int:id>/eliminar")
@permission_required("menu_type_destroy")
def eliminar(id):
    """Elimina un tipo de menú si no tiene dependencias."""
    exito, mensaje = eliminar_tipo_menu(id)
    if exito:
        current_app.logger.info("Tipo de menú eliminado. ID: %s", id)
    else:
        current_app.logger.warning(
            "Error al intentar eliminar tipo de menú ID %s: %s", id, mensaje
        )
    flash(mensaje, "exito" if exito else "error")
    return redirect(url_for("tipos_menu.index"))