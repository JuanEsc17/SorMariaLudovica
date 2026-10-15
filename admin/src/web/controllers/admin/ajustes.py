"""Controlador de la aplicación privada: ajustes del sistema."""
from flask import Blueprint, flash, redirect, render_template, request, url_for,current_app

from src.core.services.ajuste_service import MAX_ITEMS_POR_PAGINA, AjusteService
from src.web.decorators.auth import permission_required

bp = Blueprint("ajustes", __name__, url_prefix="/admin/ajustes")


@bp.get("/")
@permission_required("setting_index")
def index():
    """Muestra el formulario con los ajustes actuales"""
    return render_template(
        "ajustes/index.html",
        items=AjusteService.items_por_pagina(),
        mantenimiento=AjusteService.mantenimiento_activo(),
        mensaje=AjusteService.mensaje_mantenimiento(),
        max_items=MAX_ITEMS_POR_PAGINA,
    )


@bp.post("/preferencias")
@permission_required("setting_update")
def actualizar_preferencias():
    """Guarda solo las preferencias de visualización."""
    ok, error = AjusteService.guardar_preferencias(request.form.get("items_por_pagina"))
    if ok:
        current_app.logger.info("Preferencias de visualización actualizadas correctamente.")
    else:
        current_app.logger.warning("Error al actualizar preferencias: %s", error)
    flash("Preferencias guardadas correctamente." if ok else error,"success" if ok else "danger")
    return redirect(url_for("ajustes.index"))


@bp.post("/mantenimiento")
@permission_required("setting_update")
def actualizar_mantenimiento():
    """Guarda solo la configuración de mantenimiento."""
    ok, error = AjusteService.guardar_mantenimiento(
        request.form.get("mantenimiento_activo") == "on",
        request.form.get("mensaje_mantenimiento"),
    )
    flash("Configuración de mantenimiento guardada." if ok else error,
            "success" if ok else "danger")
    return redirect(url_for("ajustes.index"))